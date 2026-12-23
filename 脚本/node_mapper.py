#!/usr/bin/env python3
"""
节点映射工具
--------------------------------------
用手机 APP 把每个设备开关一遍，本工具捕获 CCU 的广播，得到 nodeid；
在网页上给每个 nodeid 填上「名称 + 房间」，保存到 mapping.json。

用法：
  python node_mapper.py
  浏览器打开 http://127.0.0.1:8081
  然后：手机 APP → 进入某房间 → 把每个设备开一下、关一下
  网页表格里会实时出现新的 nodeid，填名称、选房间、点保存

说明：
  - mapping.json 是最终产物，后续控制页面依赖它
  - 与 konke_gateway.py 同时运行一般没问题；若 CCU 拒绝第二个连接，先停掉网关
"""
import json
import os
import socket
import threading
import time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

CCU_IP = "192.168.1.15"
CCU_PORT = 5000
CCU_SERIAL = "123456"
WEB_PORT = 8081
HERE = os.path.dirname(os.path.abspath(__file__))
MAP_FILE = os.path.join(HERE, "mapping.json")

ROOMS = ["玄关", "客厅", "厨房", "多功能区", "儿童房", "餐厅", "次卧", "主卧", "次卫", "主卫"]

# APP 截图里的设备清单（按房间），用于下拉提示，方便对号
CATALOG = {
    "玄关": ["灯带", "筒灯", "四路情景面板"],
    "客厅": ["主灯", "筒灯", "灯带", "纱帘", "布帘", "纱帘", "布帘", "客厅空调", "空调网关", "空调", "新风", "新风1", "新风控制器", "地暖", "环境检测面板"],
    "厨房": ["筒灯"],
    "多功能区": ["主灯", "筒灯", "功能间空调"],
    "儿童房": ["主灯", "筒灯", "儿童房空调"],
    "餐厅": ["主灯"],
    "次卧": ["主灯", "筒灯", "次卧空调"],
    "主卧": ["主灯", "主灯双控", "灯带", "灯带双控", "筒灯", "纱帘", "纱帘开", "布帘", "布帘", "主卧空调"],
    "次卫": ["水池灯带", "水池镜前灯", "卫生间灯带"],
    "主卫": ["灯带", "筒灯"],
}

captured = {}   # nodeid -> {"opcodes": [...], "last": {...}, "count": n, "first": ts}
labels = {}     # nodeid -> {"name":..., "room":...}
lock = threading.Lock()

if os.path.exists(MAP_FILE):
    try:
        with open(MAP_FILE, "r", encoding="utf-8") as f:
            labels = json.load(f)
    except Exception:
        labels = {}
labels.setdefault("12", {"name": "主灯", "room": "多功能区", "type": "switch"})


def save_map():
    with open(MAP_FILE, "w", encoding="utf-8") as f:
        json.dump(labels, f, ensure_ascii=False, indent=2)


def guess_type(opcodes):
    s = " ".join(opcodes).lower()
    if "central_ac" in s: return "ac"
    if "fresh_air" in s: return "freshair"
    if "heating" in s: return "heating"
    if "curtain" in s or "move" in s or "window" in s: return "curtain"
    if "switch" in s: return "switch"
    if "sensor" in s or "illum" in s: return "sensor"
    return "status"


def on_message(msg):
    nid = str(msg.get("nodeid") or "")
    op = msg.get("opcode")
    if not nid or nid == "*" or op in ("LOGIN", "CCU_HB"):
        return
    with lock:
        c = captured.setdefault(nid, {"opcodes": [], "count": 0, "first": time.strftime("%H:%M:%S"), "last": None})
        c["count"] += 1
        c["last"] = {"ts": time.strftime("%H:%M:%S"), "opcode": op, "arg": msg.get("arg"), "status": msg.get("status")}
        if op not in c["opcodes"]:
            c["opcodes"].append(op)
        c["type"] = guess_type(c["opcodes"])
        c.setdefault("hist", []).append({"ts": time.strftime("%H:%M:%S"), "opcode": op, "arg": msg.get("arg"), "status": msg.get("status")})
        if len(c["hist"]) > 40:
            del c["hist"][:-40]


def listen_loop():
    buf = b""
    while True:
        try:
            s = socket.create_connection((CCU_IP, CCU_PORT), timeout=8)
            s.settimeout(None)
            s.sendall(("!%s$" % json.dumps({"nodeid": "*", "opcode": "LOGIN", "requester": "HJ_Server",
                        "arg": {"username": "admin", "password": "admin", "seq": "", "device": "",
                                "zkid": CCU_SERIAL, "version": ""}})).encode())
            print("[mapper] 已连接 CCU，等待 APP 操作…", flush=True)
            def hb():
                while True:
                    time.sleep(30)
                    try: s.sendall(b'!{"nodeid":"*","opcode":"CCU_HB","arg":"*","requester":"HJ_Server"}$')
                    except Exception: return
            threading.Thread(target=hb, daemon=True).start()
            while True:
                data = s.recv(4096)
                if not data:
                    raise ConnectionError("closed")
                buf += data
                while True:
                    i = buf.find(b"!")
                    if i < 0: buf = b""; break
                    j = buf.find(b"$", i + 1)
                    if j < 0: buf = buf[i:]; break
                    raw = buf[i + 1:j].strip().rstrip(b"\n"); buf = buf[j + 1:]
                    if not raw: continue
                    try: on_message(json.loads(raw.decode()))
                    except Exception: pass
        except Exception as e:
            print("[mapper] 连接断开: %s，5 秒后重连" % e, flush=True)
            time.sleep(5)


PAGE = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>节点映射</title><style>
body{font-family:"Microsoft YaHei",system-ui,sans-serif;background:#f5f6fa;margin:0;padding:20px;color:#1f2430}
h1{font-size:18px;margin:0 0 6px}p{color:#8a90a0;font-size:13px;margin:0 0 16px}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 4px 16px rgba(0,0,0,.05)}
th,td{padding:10px 12px;border-bottom:1px solid #eef0f4;font-size:13px;text-align:left;vertical-align:middle}
th{background:#fafbfd;color:#8a90a0;font-weight:500}
.new{background:#fff8e5}.done td{background:#f3fbf6}
input,select{font:inherit;padding:6px 8px;border:1px solid #dfe2ea;border-radius:8px}
input{width:140px}button{padding:6px 12px;border:none;border-radius:8px;background:#4f6bed;color:#fff;cursor:pointer}
code{font-size:12px;background:#f1f2f6;padding:2px 6px;border-radius:5px}
.muted{color:#8a90a0;font-size:12px}
</style></head><body>
<h1>节点映射</h1>
<p>用手机 APP 把每个设备开一下、关一下；新节点会以黄色行出现在最上面。填名称、选房间后点保存。</p>
<table><thead><tr><th>节点</th><th>推断类型</th><th>最近消息</th><th>次数</th><th>名称</th><th>房间</th><th></th></tr></thead>
<tbody id="tb"></tbody></table>
<script>
const ROOMS=__ROOMS__,CAT=__CAT__;
async function load(){
  const r=await fetch('/api/nodes').then(x=>x.json());
  const tb=document.getElementById('tb');tb.innerHTML='';
  r.nodes.sort((a,b)=>(a.label?1:0)-(b.label?1:0)||b.count-a.count);
  for(const n of r.nodes){
    const tr=document.createElement('tr');tr.className=n.label?'done':'new';
    const opts=ROOMS.map(x=>`<option ${n.label&&n.label.room===x?'selected':''}>${x}</option>`).join('');
    const nameList=(CAT[n.label?.room]||[]).map(x=>`<option value="${x}">`).join('');
    tr.innerHTML=`<td><code>#${n.nodeid}</code></td><td>${n.type}</td>
      <td class="muted">${n.last?n.last.opcode+' · '+JSON.stringify(n.last.arg):'—'}</td><td>${n.count}</td>
      <td><input list="dl_${n.nodeid}" value="${n.label?n.label.name:''}" placeholder="设备名"><datalist id="dl_${n.nodeid}">${nameList}</datalist></td>
      <td><select>${opts}</select></td><td><button>保存</button></td>`;
    tr.querySelector('button').onclick=async()=>{
      const body={nodeid:n.nodeid,name:tr.querySelector('input').value,room:tr.querySelector('select').value,type:n.type};
      await fetch('/api/label',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
      load();
    };
    tb.appendChild(tr);
  }
}
load();setInterval(load,4000);
</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _json(self, o):
        b = json.dumps(o, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith("/api/nodes"):
            with lock:
                nodes = [{"nodeid": k, **v, "label": labels.get(k)} for k, v in captured.items()]
            for k in labels:
                if k not in captured:
                    nodes.append({"nodeid": k, "opcodes": [], "count": 0, "type": labels[k].get("type", "switch"), "last": None, "label": labels[k]})
            self._json({"nodes": nodes})
        else:
            html = PAGE.replace("__ROOMS__", json.dumps(ROOMS, ensure_ascii=False)).replace("__CAT__", json.dumps(CATALOG, ensure_ascii=False))
            b = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

    def do_POST(self):
        if self.path == "/api/label":
            n = int(self.headers.get("Content-Length") or 0)
            req = json.loads(self.rfile.read(n))
            labels[str(req["nodeid"])] = {"name": req["name"], "room": req["room"], "type": req.get("type", "switch")}
            save_map()
            self._json({"ok": True})


if __name__ == "__main__":
    print("节点映射工具  →  http://127.0.0.1:%d" % WEB_PORT)
    threading.Thread(target=listen_loop, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", WEB_PORT), H).serve_forever()
