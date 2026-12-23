#!/usr/bin/env python3
"""
小智AI ↔ Konke 网关桥接
--------------------------------------
主动 WebSocket 连出到小智 MCP 接入点（无需公网暴露），
把家庭设备作为 MCP 工具暴露给小智云端 LLM，
指令通过本机网关 (http://127.0.0.1:8080) 转发到 CCU。

运行：pip install websockets && python xiaozhi_bridge.py
"""
import asyncio
import json
import time
import urllib.request
import urllib.error
import os

try:
    import websockets
except ImportError:
    print("请先执行: pip install websockets")
    raise SystemExit(1)

# ================== 配置 ==================
MCP_ENDPOINT = ("wss://api.xiaozhi.me/mcp/?token=<在此填入自己的接入令牌>")
GATEWAY = "http://127.0.0.1:8080"
MAPPING_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mapping.json")
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "xiaozhi_bridge.log")
HEARTBEAT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".mcp_heartbeat")
# ==========================================

def log(msg):
    line = time.strftime("[%m-%d %H:%M:%S]") + " " + msg
    print(line, flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass

# ---------- 设备目录 ----------
def load_devices():
    """从 mapping.json 构建设备目录，status 类设备不暴露"""
    try:
        with open(MAPPING_FILE, encoding="utf-8") as f:
            m = json.load(f)
    except Exception as e:
        log(f"mapping.json 读取失败: {e}")
        m = {}
    devs = []
    for key, v in m.items():
        t = v.get("type", "switch")
        if t in ("status",):
            continue
        nid = str(v.get("nodeid") or key)
        if not nid.isdigit():
            nid = "".join(c for c in key if c.isdigit())
        devs.append({
            "full": (v.get("room", "") + v.get("name", "")).replace(" ", ""),
            "room": v.get("room", ""), "name": v.get("name", ""),
            "type": t, "nodeid": nid, "note": v.get("note", ""),
        })
    return devs

DEVICES = load_devices()

def find_device(name):
    """按名称模糊匹配设备；歧义时返回候选列表"""
    key = (name or "").replace(" ", "").replace("·", "")
    # 1) 全名精确匹配
    exact = [d for d in DEVICES if d["full"] == key or d["name"] == key]
    if exact:
        return exact
    # 2) 去掉括号备注后的精确匹配（如 "客厅空调" 匹配 "客厅空调(风机盘管)"）
    cands = []
    for d in DEVICES:
        short = d["name"].split("(")[0]
        if key == d["room"] + short or key == short:
            cands.append(d)
    if cands:
        return cands
    # 3) 包含式模糊匹配
    cands = [d for d in DEVICES
             if key.endswith(d["name"].split("(")[0]) or d["full"].endswith(key)]
    return cands

def gateway_post(payload):
    req = urllib.request.Request(GATEWAY + "/api/control",
                                 data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return {"status": "error", "message": str(e)}

def gateway_get_status():
    try:
        with urllib.request.urlopen(GATEWAY + "/api/status", timeout=8) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}

# ---------- 工具实现 ----------
def _send_frames(dev, frames):
    outs = []
    for f in frames:
        resp = gateway_post({"nodeid": dev["nodeid"], **f})
        outs.append(f"{f['opcode']} {f['arg']} → {resp.get('status')}")
    return "；".join(outs)

def tool_control_light(device_name, turn_on):
    hits = find_device(device_name)
    if not hits: return f"未找到设备「{device_name}」"
    if len(hits) > 1: return "匹配到多个设备：" + "、".join(h["full"] for h in hits) + "，请说明房间"
    d = hits[0]
    return f"{d['full']}：{_send_frames(d, [{'opcode': 'SWITCH', 'arg': 'ON' if turn_on else 'OFF', 'operateid': '3'}])}"

def tool_control_curtain(device_name, action):
    hits = find_device(device_name)
    if not hits: return f"未找到设备「{device_name}」"
    if len(hits) > 1: return "匹配到多个设备：" + "、".join(h["full"] for h in hits) + "，请说明房间"
    d = hits[0]
    a = {"open": "OPEN", "stop": "STOP", "close": "CLOSE"}.get(action.lower(),
         {"开": "OPEN", "停": "STOP", "暂停": "STOP", "关": "CLOSE"}.get(action, ""))
    if not a: return "action 只支持 open/stop/close"
    frames = [{"opcode": "SWITCH", "arg": a, "operateid": "3"}]
    link = [x for x in DEVICES if x["room"] == d["room"] and x["name"].find("联动") >= 0 and x["type"] == "curtain"]
    if link and d["name"].find("纱帘") >= 0:
        frames.append({"opcode": "SWITCH", "arg": a, "operateid": "3"})  # 联动节点另行处理
    return f"{d['full']}：{_send_frames(d, frames)}"

AC_MODE_MAP = {"制冷": "COLD", "制热": "HOT", "送风": "AIR_SUPPLY", "除湿": "DEHUMIDIFICATION", "自动": "AUTO"}
FAN_MAP = {"低": "LOW", "中": "MID", "高": "HIGH", "自动": "AUTO"}
FA_SPEED_MAP = {"低": "LOW", "中": "MID", "高": "HIGH"}

def tool_control_ac(device_name, power=None, mode=None, temperature=None, fan_speed=None):
    hits = [h for h in find_device(device_name) if h["type"] == "ac"]
    if not hits: return f"未找到空调「{device_name}」"
    if len(hits) > 1: return "匹配到多个空调：" + "、".join(h["full"] for h in hits)
    d = hits[0]
    state = {"fanSpeed": FAN_MAP.get(fan_speed, "AUTO"), "on": bool(power),
             "runModel": AC_MODE_MAP.get(mode, "COLD"), "settingTemperature": float(temperature) if temperature else 26}
    if "FAN_COIL" in d.get("note", ""):
        frames = [{"opcode": "SWITCH", "arg": "ON" if state["on"] else "OFF", "operateid": "3"},
                  {"opcode": "FAN_COIL_SET_RUN_MODEL", "arg": "WIND" if state["runModel"] == "AIR_SUPPLY" else state["runModel"], "operateid": "3"},
                  {"opcode": "FAN_COIL_SET_TEMPERATURE", "arg": str(int(state["settingTemperature"])), "operateid": "3"}]
    else:
        frames = [{"opcode": "SET_CENTRAL_AC_INDOOR_UNIT", "arg": state, "operateid": "3"}]
    return f"{d['full']}：{_send_frames(d, frames)}"

def tool_control_fresh_air(device_name, power=None, speed=None):
    hits = [h for h in find_device(device_name) if h["type"] == "freshair"]
    if not hits: return f"未找到新风「{device_name}」"
    if len(hits) > 1: return "匹配到多个新风：" + "、".join(h["full"] for h in hits)
    d = hits[0]
    frames = [{"opcode": "FRESH_AIR_SWITCH", "arg": "ON" if power else "OFF", "operateid": "3"}]
    if speed:
        s = FA_SPEED_MAP.get(speed)
        if s: frames.append({"opcode": "FRESH_AIR_SPEED_SET", "arg": s, "operateid": "3"})
    return f"{d['full']}：{_send_frames(d, frames)}"

def tool_control_heating(device_name, power=None, temperature=None):
    hits = [h for h in find_device(device_name) if h["type"] == "heating"]
    if not hits: return f"未找到地暖「{device_name}」"
    d = hits[0]
    frames = [{"opcode": "SWITCH", "arg": "ON" if power else "OFF", "operateid": "3"}]
    if temperature:
        frames.append({"opcode": "SET_WORK_TEMPERATURE", "arg": str(float(temperature)), "operateid": "3"})
    return f"{d['full']}：{_send_frames(d, frames)}"

def tool_query_devices():
    s = gateway_get_status()
    states = s.get("states", {}) if isinstance(s, dict) else {}
    lines = []
    for d in DEVICES:
        m = states.get(d["nodeid"])
        cur = f"{m.get('opcode')}={m.get('arg')}" if m else "无状态"
        lines.append(f"{d['full']}（{d['type']}） {cur}")
    return "\n".join(lines)

# ---------- MCP 工具定义 ----------
TOOLS = [
    {"name": "control_light", "description": "开关灯。device_name 用「房间+灯名」如 客厅主灯/次卧筒灯/玄关灯带",
     "inputSchema": {"type": "object", "properties": {
         "device_name": {"type": "string", "description": "设备全名，如 客厅主灯"},
         "turn_on": {"type": "boolean", "description": "true开灯 false关灯"}},
         "required": ["device_name", "turn_on"]}},
    {"name": "control_curtain", "description": "控制窗帘。action: open开 stop暂停 close关",
     "inputSchema": {"type": "object", "properties": {
         "device_name": {"type": "string"}, "action": {"type": "string", "enum": ["open", "stop", "close"]}},
         "required": ["device_name", "action"]}},
    {"name": "control_ac", "description": "控制空调。mode: 制冷/制热/送风/除湿/自动；fan_speed: 低/中/高/自动；temperature: 16-32",
     "inputSchema": {"type": "object", "properties": {
         "device_name": {"type": "string"}, "power": {"type": "boolean"},
         "mode": {"type": "string"}, "temperature": {"type": "number"}, "fan_speed": {"type": "string"}},
         "required": ["device_name"]}},
    {"name": "control_fresh_air", "description": "控制新风。speed: 低/中/高",
     "inputSchema": {"type": "object", "properties": {
         "device_name": {"type": "string"}, "power": {"type": "boolean"}, "speed": {"type": "string"}},
         "required": ["device_name", "power"]}},
    {"name": "control_heating", "description": "控制地暖。temperature: 设定温度",
     "inputSchema": {"type": "object", "properties": {
         "device_name": {"type": "string"}, "power": {"type": "boolean"}, "temperature": {"type": "number"}},
         "required": ["device_name", "power"]}},
    {"name": "query_devices", "description": "查询全部设备清单和当前状态（无参数）",
     "inputSchema": {"type": "object", "properties": {}}},
]

TOOL_FUNCS = {
    "control_light": tool_control_light,
    "control_curtain": tool_control_curtain,
    "control_ac": tool_control_ac,
    "control_fresh_air": tool_control_fresh_air,
    "control_heating": tool_control_heating,
    "query_devices": lambda: tool_query_devices(),
}

# ---------- MCP 会话 ----------
async def handle_message(ws, msg_id, method, params):
    if method == "initialize":
        result = {"protocolVersion": (params or {}).get("protocolVersion", "2024-11-05"),
                  "capabilities": {"tools": {}},
                  "serverInfo": {"name": "konke-gateway", "version": "1.0.0"}}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        name = (params or {}).get("name", "")
        args = (params or {}).get("arguments", {}) or {}
        log(f"工具调用 {name} {json.dumps(args, ensure_ascii=False)}")
        try:
            fn = TOOL_FUNCS.get(name)
            text = await asyncio.to_thread(fn, **args) if fn else f"未知工具 {name}"
            err = False
        except Exception as e:
            text, err = f"执行失败: {e}", True
        log(f"工具结果: {text}")
        result = {"content": [{"type": "text", "text": text}], "isError": err}
    elif method == "ping":
        result = {}
    else:
        log(f"未知方法: {method}")
        return
    await ws.send(json.dumps({"jsonrpc": "2.0", "id": msg_id, "result": result}, ensure_ascii=False))

async def _hb_writer():
    """连接期间每 30 秒写一次心跳文件，供网关判断 MCP 是否在线"""
    while True:
        try:
            with open(HEARTBEAT_FILE, "w") as f:
                f.write(str(time.time()))
        except Exception:
            pass
        await asyncio.sleep(30)

async def session():
    async with websockets.connect(MCP_ENDPOINT, max_size=None) as ws:
        log("已连接小智 MCP 接入点")
        hb = asyncio.create_task(_hb_writer())
        try:
            async for raw in ws:
                try:
                    obj = json.loads(raw)
                    # 兼容 {type:"mcp", payload:{...}} 包装
                    if isinstance(obj, dict) and "payload" in obj and isinstance(obj["payload"], dict):
                        obj = obj["payload"]
                    method = obj.get("method")
                    msg_id = obj.get("id")
                    if method:
                        log(f"← {method} id={msg_id}")
                        if msg_id is not None:
                            await handle_message(ws, msg_id, method, obj.get("params"))
                        elif method == "notifications/initialized":
                            log("握手完成，工具已就绪")
                    else:
                        log(f"← 响应: {raw[:200]}")
                except Exception as e:
                    log(f"消息处理异常: {e} raw={raw[:200]}")
        finally:
            hb.cancel()

async def main():
    log(f"设备目录 {len(DEVICES)} 个: " + "、".join(d["full"] for d in DEVICES))
    while True:
        try:
            await session()
        except Exception as e:
            log(f"连接断开: {e}，10 秒后重连")
        await asyncio.sleep(10)

if __name__ == "__main__":
    asyncio.run(main())
