#!/usr/bin/env python3
"""
Konke CCU 局域网控制网关（最小可用版）
--------------------------------------
浏览器 ──HTTP──▶ 本脚本 ──TCP 5000──▶ CCU ──Zigbee──▶ 灯

用法：
  1. 电脑连到和 CCU 同一个路由器的 WiFi（CCU 在 192.168.1.x）
  2. python konke_gateway.py
  3. 浏览器打开 http://127.0.0.1:8080（本机）或 http://<电脑IP>:8080（手机，同一 WiFi）

接口：
  GET  /              控制页面（同目录下的 单灯控制.html）
  GET  /api/status    {"connected":bool,"nodeid":"12","state":{...}}
  POST /api/control   {"action":"on"|"off"}  → CCU 原始响应

已验证的协议事实（来自你的逆向记录）：
  - TCP 192.168.1.15:5000，帧格式 !{JSON}$
  - LOGIN: admin/admin，seq=""，zkid=序列号 → error_code 0
  - 开关灯: nodeid=12, opcode=SWITCH, arg="ON"/"OFF"（大写），operateid="3"
  - CCU 回包格式 !{...}\n$，多帧以 $! 相连
"""
import json
import os
import socket
import sys
import threading
import time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

# ================== 配置 ==================
CCU_IP = "192.168.1.15"
CCU_PORT = 5000
CCU_SERIAL = "123456"          # 不带 CCU_ 前缀
NODE_ID = "12"                 # 已验证可控制的灯节点
WEB_PORT = 8080
HEARTBEAT_SEC = 30
# ==========================================

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE_FILE = os.path.join(HERE, "家庭控制页面.html")
SCREEN_FILE = os.path.join(HERE, "家庭中控大屏.html")
MCP_HB_FILE = os.path.join(HERE, ".mcp_heartbeat")
MCP_HB_TTL = 90          # 心跳文件超过 90 秒未更新视为 MCP 离线


def mcp_online():
    """小智桥接进程每 30 秒写一次 .mcp_heartbeat，据此判断 MCP 是否在线"""
    try:
        return (time.time() - os.path.getmtime(MCP_HB_FILE)) < MCP_HB_TTL
    except OSError:
        return False


def log(msg):
    print(time.strftime("[%H:%M:%S]"), msg, flush=True)


class CCUClient:
    """维持一条到 CCU 的长连接：登录、收包、心跳、断线重连"""

    def __init__(self):
        self.sock = None
        self.buf = b""
        self.connected = False
        self.last_error = None
        self.states = {}            # nodeid -> 最近一条推送/响应
        self._lock = threading.Lock()
        self._pending = {}          # (opcode,nodeid) -> [Event, result]
        self._login_ok = threading.Event()
        self._stop = threading.Event()

    # ---------- 帧处理 ----------
    @staticmethod
    def frame(obj):
        return ("!" + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "$").encode()

    def _send(self, obj):
        self.sock.sendall(self.frame(obj))

    def _dispatch(self, msg):
        op = msg.get("opcode")
        if op == "LOGIN":
            if msg.get("status") == "success":
                self._login_ok.set()
            else:
                self.last_error = "登录失败 error_code=%s" % (msg.get("arg") or {}).get("error_code")
                self._login_ok.set()
            return
        if op == "CCU_HB":
            return
        nid = msg.get("nodeid")
        if nid and nid != "*":
            self.states[nid] = msg
        key = (op, nid)
        waiter = self._pending.pop(key, None)
        if waiter:
            waiter[1] = msg
            waiter[0].set()

    def _reader(self):
        """独立收包线程：负责所有入站数据"""
        while not self._stop.is_set():
            try:
                data = self.sock.recv(4096)
                if not data:
                    raise ConnectionError("CCU 关闭了连接")
                self.buf += data
                # 解析 !{...}$ 帧（容忍 \n 和 $! 连帧）
                while True:
                    i = self.buf.find(b"!")
                    if i < 0:
                        self.buf = b""
                        break
                    j = self.buf.find(b"$", i + 1)
                    if j < 0:
                        self.buf = self.buf[i:]
                        break
                    raw = self.buf[i + 1:j].strip().rstrip(b"\n")
                    self.buf = self.buf[j + 1:]
                    if not raw:
                        continue
                    try:
                        self._dispatch(json.loads(raw.decode("utf-8")))
                    except Exception:
                        pass
            except Exception as e:
                self.connected = False
                self.last_error = "连接中断: %s" % e
                log(self.last_error)
                return

    # ---------- 连接 ----------
    def connect(self):
        try:
            s = socket.create_connection((CCU_IP, CCU_PORT), timeout=8)
            s.settimeout(None)
            with self._lock:
                self.sock = s
                self.buf = b""
                self._login_ok = threading.Event()
                self.last_error = None
            threading.Thread(target=self._reader, daemon=True).start()
            self._send({
                "nodeid": "*", "opcode": "LOGIN", "requester": "HJ_Server",
                "arg": {"username": "admin", "password": "admin", "seq": "",
                        "device": "", "zkid": CCU_SERIAL, "version": ""},
            })
            if not self._login_ok.wait(8):
                self.last_error = "登录超时（检查 IP / 序列号，CCU 可能因多次失败登录锁定，需断电重启）"
                return False
            if self.last_error:
                return False
            self.connected = True
            log("已登录 CCU %s:%s" % (CCU_IP, CCU_PORT))
            return True
        except Exception as e:
            self.last_error = "无法连接 CCU: %s" % e
            log(self.last_error)
            return False

    def run(self):
        """后台循环：保持连接 + 心跳"""
        threading.Thread(target=self._heartbeat, daemon=True).start()
        while not self._stop.is_set():
            if not self.connected and not self.connect():
                time.sleep(5)
            else:
                time.sleep(2)

    def _heartbeat(self):
        while not self._stop.is_set():
            time.sleep(HEARTBEAT_SEC)
            if self.connected:
                try:
                    with self._lock:
                        self._send({"nodeid": "*", "opcode": "CCU_HB", "arg": "*", "requester": "HJ_Server"})
                except Exception as e:
                    self.connected = False
                    self.last_error = "心跳失败: %s" % e

    # ---------- 控制 ----------
    def switch(self, nodeid, action, extra=None):
        """兼容两种入参：
        - {"action":"on"/"off", "nodeid":..}              （单灯控制页）
        - {"opcode":.., "arg":.., "operateid":..}         （家庭控制页，直接透传）"""
        if extra and "opcode" in extra and "arg" is not None and "arg" in extra:
            return self._raw(extra)
        if not action:
            return {"status": "error", "message": "缺少 action 或 opcode/arg"}
        action = action.upper()
        if action not in ("ON", "OFF"):
            return {"status": "error", "message": "action 必须是 on/off"}
        return self._raw({"nodeid": nodeid, "opcode": "SWITCH", "arg": action,
                          "operateid": "3", "requester": "HJ_Server"})

    def _raw(self, frame):
        """发送任意控制帧并等待回包"""
        nodeid = str(frame.get("nodeid"))
        opcode = frame.get("opcode")
        frame.setdefault("requester", "HJ_Server")   # 缺 requester 时 CCU 会挂起不响应
        if not self.connected:
            return {"status": "error", "message": "CCU 未连接", "detail": self.last_error}
        waiter = [threading.Event(), None]
        self._pending[(opcode, nodeid)] = waiter
        with self._lock:
            try:
                self._send(frame)
            except Exception as e:
                self.connected = False
                self._pending.pop((opcode, nodeid), None)
                return {"status": "error", "message": "发送失败: %s" % e}
        waiter[0].wait(4)
        self._pending.pop((opcode, nodeid), None)
        return waiter[1] or {"status": "timeout", "message": "4 秒内未收到 CCU 响应"}

    def status(self):
        return {
            "connected": self.connected,
            "ccu": "%s:%s" % (CCU_IP, CCU_PORT),
            "nodeid": NODE_ID,
            "last_error": self.last_error,
            "mcp_online": mcp_online(),
            "state": self.states.get(NODE_ID),
            "states": self.states,   # 所有节点的最近一条消息，供页面同步设备状态
        }


ccu = CCUClient()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            try:
                with open(PAGE_FILE, "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except FileNotFoundError:
                self._json({"error": "缺少 家庭控制页面.html，请与脚本放在同一目录"}, 500)
        elif path in ("/screen", "/bigscreen"):
            try:
                with open(SCREEN_FILE, "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except FileNotFoundError:
                self._json({"error": "缺少 家庭中控大屏.html，请与脚本放在同一目录"}, 500)
        elif path == "/api/status":
            self._json(ccu.status())
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        if self.path.split("?")[0] != "/api/control":
            return self._json({"error": "not found"}, 404)
        try:
            length = int(self.headers.get("Content-Length") or 0)
            req = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            return self._json({"status": "error", "message": "请求体不是合法 JSON"}, 400)
        action = req.get("action", "")
        nodeid = str(req.get("nodeid") or NODE_ID)
        opcode = req.get("opcode")
        if opcode:
            log("控制 %s -> %s %s" % (nodeid, opcode, req.get("arg")))
        else:
            log("控制 %s -> %s" % (nodeid, action))
        self._json(ccu.switch(nodeid, action, extra=req))


def main():
    print("=" * 56)
    print(" Konke 单灯控制网关")
    print(" CCU %s:%s   序列号 %s   目标节点 %s" % (CCU_IP, CCU_PORT, CCU_SERIAL, NODE_ID))
    print(" 网页: http://127.0.0.1:%d  或  http://<本机IP>:%d" % (WEB_PORT, WEB_PORT))
    print("=" * 56)
    threading.Thread(target=ccu.run, daemon=True).start()
    try:
        ThreadingHTTPServer(("0.0.0.0", WEB_PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        ccu._stop.set()
        print("\n已退出")


if __name__ == "__main__":
    main()
