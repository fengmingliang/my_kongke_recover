"""
控客云协议监听器 —— mitmproxy 插件
------------------------------------------------
用法（由 start_sniffer.ps1 启动）：
  mitmdump -s konke_sniffer.py -p 8080 --listen-host 0.0.0.0

做什么：
  1. 只记录 *ikonke.com / *ikonkekit.com / *konke* 的流量，其余放行不记
  2. 请求头全量记录，Authorization 脱敏（只留前 6 位）
  3. 自动解析 POST device/action/control：
       userDeviceId → 设备名（先抓到一次 GET user/device 响应后建立映射）
       输出 ActionName + extension，并附上云端应答
  4. 记录 WebSocket 的真实 URL 和每条消息（解决之前没抓到的推送格式）
  5. 两份输出（目录 capture/）：
       konke_capture.jsonl   机器可读，每行一条记录
       konke_capture.log     人可读，终端同步打印

配合手机：Wi-Fi 代理指向本机 8080，并安装 mitmproxy 证书（见 start_sniffer.ps1 里的说明）。
"""
import json
import os
import time

from mitmproxy import http  # noqa: F401  (mitmproxy 12: WebSocket 钩子也传 HTTPFlow)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "capture")
JSONL = os.path.join(OUT_DIR, "konke_capture.jsonl")
TEXT = os.path.join(OUT_DIR, "konke_capture.log")

HOST_HINTS = ("ikonke", "konke")
SENSITIVE_HEADERS = ("authorization", "cookie", "token")

# userDeviceId -> deviceName，由 GET user/device 的响应自动填充
_device_names = {}


def _now():
    return time.strftime("%H:%M:%S")


def _write(kind, obj, text):
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(JSONL, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": time.time(), "kind": kind, **obj}, ensure_ascii=False) + "\n")
    with open(TEXT, "a", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text, flush=True)


def _is_target(host):
    h = (host or "").lower()
    return any(k in h for k in HOST_HINTS)


def _mask_headers(hd):
    out = {}
    for k, v in hd.items():
        if k.lower() in SENSITIVE_HEADERS:
            out[k] = (v[:6] + "…") if len(v) > 6 else "***"
        else:
            out[k] = v
    return out


def _json(text):
    try:
        return json.loads(text)
    except Exception:
        return None


def _learn_devices(body):
    """从 GET user/device 的响应里学 userDeviceId → 设备名"""
    data = _json(body)
    if not isinstance(data, dict):
        return
    items = data.get("data")
    if not isinstance(items, list):
        return
    n = 0
    for d in items:
        if isinstance(d, dict) and d.get("userDeviceId"):
            name = d.get("deviceName") or d.get("name") or ""
            room = d.get("roomName") or d.get("room") or ""
            _device_names[str(d["userDeviceId"])] = (room + "/" if room else "") + name
            n += 1
    if n:
        _write("device_map", {"count": n, "names": _device_names},
               "[%s] 已学习 %d 个设备名（userDeviceId→名称）" % (_now(), n))


def _fmt_control(body_text):
    body = _json(body_text) or {}
    ud = str(body.get("userDeviceId"))
    name = _device_names.get(ud, "?")
    return ud, name, body.get("name"), body.get("extension"), body.get("messageId")


def request(flow: http.HTTPFlow):
    if not _is_target(flow.request.host):
        _non_target(flow)   # 非控客域名只记到 diagnose.log，不污染主日志
        return
    req = flow.request
    path = req.path.split("?")[0]
    body_text = req.get_text(strict=False) or ""
    entry = {"method": req.method, "host": req.host, "path": req.path,
             "headers": _mask_headers(req.headers), "body": _json(body_text) or body_text[:2000]}

    # 控制指令：单独高亮
    if req.method == "POST" and path.endswith("/device/action/control"):
        ud, dev, action, ext, mid = _fmt_control(body_text)
        flow.metadata["konke_control"] = (ud, dev, action, ext)
        text = ("\n" + "=" * 72 +
                "\n[%s] ★ 云端控制  %s%s" % (_now(), ud, ("  " + dev) if dev else "  (设备名未知，先在App刷新设备列表)") +
                "\n    ActionName : %s" % action +
                "\n    extension  : %s" % json.dumps(ext, ensure_ascii=False) +
                "\n    messageId  : %s" % mid +
                "\n    完整请求体 : %s" % json.dumps(_json(body_text), ensure_ascii=False) +
                "\n" + "-" * 72)
        _write("control_request", entry, text)
    else:
        text = "[%s] %s %s%s  body=%s" % (_now(), req.method, req.host, req.path,
                                         json.dumps(_json(body_text), ensure_ascii=False)[:200] if body_text else "")
        _write("request", entry, text)


def response(flow: http.HTTPFlow):
    if not _is_target(flow.request.host):
        return
    resp = flow.response
    body_text = resp.get_text(strict=False) or ""
    path = flow.request.path.split("?")[0]
    entry = {"status": resp.status_code, "path": flow.request.path}

    if "konke_control" in flow.metadata:
        ud, dev, action, ext = flow.metadata["konke_control"]
        ans = _json(body_text) or body_text[:300]
        text = ("[%s]   ↳ 云端应答 : %s" % (_now(), json.dumps(ans, ensure_ascii=False)) +
                "\n" + "=" * 72)
        _write("control_response", {**entry, "userDeviceId": ud, "action": action, "resp": ans}, text)
        return

    if "/user/device" in path and flow.request.method == "GET":
        _learn_devices(body_text)
        text = "[%s] ← %s %s  (设备列表，已用于建立ID→名称映射)" % (_now(), resp.status_code, path)
    else:
        text = "[%s] ← %s %s  %s" % (_now(), resp.status_code, path,
                                     json.dumps(_json(body_text), ensure_ascii=False)[:200] if body_text else "")
    # 账号相关接口：把完整响应正文也存入 jsonl（含令牌，仅本机保存，对外分享前需脱敏）
    if path.startswith("/account/") or path in ("/api/push/user", "/api/ys/token"):
        entry["resp"] = _json(body_text) or body_text[:2000]
    _write("response", entry, text)


# ---------------- WebSocket 推送 ----------------
def websocket_start(flow: http.HTTPFlow):
    if not _is_target(flow.request.host):
        return
    url = "wss://%s%s" % (flow.request.host, flow.request.path)
    _write("ws_open", {"url": url, "headers": _mask_headers(flow.request.headers)},
           "\n[%s] ◆ WebSocket 连接: %s\n    握手头: %s" % (_now(), url, json.dumps(_mask_headers(flow.request.headers), ensure_ascii=False)))


def websocket_message(flow: http.HTTPFlow):
    if not _is_target(flow.request.host):
        return
    m = flow.websocket.messages[-1]
    content = m.content
    if isinstance(content, bytes):
        content = content.decode("utf-8", "replace")
    direction = "App→云" if m.from_client else "云→App"
    parsed = _json(content)
    _write("ws_message", {"dir": direction, "data": parsed or content[:2000]},
           "[%s]   %s  %s" % (_now(), direction, json.dumps(parsed, ensure_ascii=False) if parsed else content[:300]))


def done():
    _write("done", {}, "[%s] 监听结束" % _now())


# ---------------- 诊断：握手失败 / 代理 CONNECT / 非目标域名 ----------------
DIAG = os.path.join(OUT_DIR, "diagnose.log")


def _diag(text):
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(DIAG, "a", encoding="utf-8") as f:
        f.write("%s %s\n" % (_now(), text))
    print("%s %s" % (_now(), text), flush=True)


def tls_failed_client(*args):
    """手机不信任证书时触发。写成这种宽松签名，兼容 mitmproxy 各版本。"""
    host, err = "?", "?"
    for a in args:
        sni = None
        if hasattr(a, "client_conn"):
            sni = getattr(a.client_conn, "sni", None)
        if not sni and hasattr(a, "context") and hasattr(a.context, "client"):
            sni = getattr(a.context.client, "sni", None)
        if sni:
            host = sni
        if hasattr(a, "client_conn") and not sni:
            host = str(getattr(a.client_conn, "address", "")) or host
        if isinstance(a, str):
            err = a
    _diag("✗ TLS 握手失败 host=%s err=%s  → 多半是手机未安装/未信任证书" % (host, err))


def http_connect(flow):
    _diag("→ CONNECT %s  (手机已连上代理，正在尝试解密该域名)" % flow.request.host)


def _non_target(flow):
    """非控客域名只记一行到 diagnose.log，不污染主日志"""
    if flow.request.method != "CONNECT":
        _diag("· 旁路流量 %s %s%s" % (flow.request.method, flow.request.host, flow.request.path[:60]))
