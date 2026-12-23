#!/usr/bin/env python3
"""
Konke 云端控制客户端（从 控客智能 v2.9.5 APK 静态分析还原）
----------------------------------------------------------
链路：本脚本 ──HTTPS JSON──▶ kapp.ikonke.com ──▶ CCU ──▶ 设备
用途：不在家 / CCU 局域网不可达时的远程控制兜底；在家仍优先用 konke_gateway.py 的 TCP 5000。

协议事实（来源：smali_classes2/com/konke/api/...）：
  - 登录   POST /api/account/login   body {"username","userPassword"}（明文密码走 HTTPS，无哈希）
  - 鉴权头 Authorization = 登录返回的 accessToken（原样，无 Bearer 前缀）
  - 公共头 appKey / language / version / timeZone / homeId（RetrofitUtil.getRequestHeadersAddHomeId）
  - 控制   POST /api/device/action/control
           body {"userDeviceId":<int>,"name":"<DeviceActionName>","extension":{...},"messageId":"<uuid>"}
  - 设备列表 GET /api/user/device?homeId=...

用法：
  python konke_cloud.py login                      登录并缓存 token
  python konke_cloud.py devices                    列出设备（userDeviceId / 名称 / 类型）
  python konke_cloud.py state  <userDeviceId>      读取设备当前状态（extension）
  python konke_cloud.py on  <userDeviceId>         开
  python konke_cloud.py off <userDeviceId>         关
  python konke_cloud.py ac   <id> temp 26 | mode hot | speed auto | swing down
  python konke_cloud.py fh   <id> temp 30 | mode 1          （地暖）
  python konke_cloud.py fa   <id> mode 1 | speed 2           （新风）
  python konke_cloud.py light   <id> brightness 80 | ct 3000 | brightness-ct 80 3000 | rgb 255 200 100
  python konke_cloud.py curtain  <id> position 50 | angle 45
  python konke_cloud.py scene <sceneId>                     执行场景
  python konke_cloud.py raw <userDeviceId> <ActionName> '<json extension>'
  例：python konke_cloud.py raw 12345 SetBrightness '{"brightness":80}'

凭据：读环境变量 KONKE_USER / KONKE_PWD，或同目录 konke_cloud.env（KONKE_USER=... / KONKE_PWD=...）。
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

# ================== 常量（来自 APK，不是用户隐私） ==================
APP_KEY = "1592290148"                       # BuildConfig.APP_API_KEY
BASE = "https://kapp.ikonke.com/api/"        # 主云；备用 https://kapp.ikonkekit.com/api/
BASE_ROOT = "https://kapp.ikonke.com/"      # 账号类接口（login/logout/user…）在根路径，不带 /api/
ROOT_PREFIXES = ("account/", "login", "logout", "region", "register", "check/", "forget/", "send/")  # 这些走根路径
APP_VERSION = "2.9.5"                        # 与 APK 版本一致，服务端可能据此做兼容判断
# ===================================================================

HERE = os.path.dirname(os.path.abspath(__file__))
ENV_FILE = os.path.join(HERE, "konke_cloud.env")
TOKEN_FILE = os.path.join(HERE, ".konke_token.json")
TIMEOUT = 15


# ---------------- 凭据 / token ----------------
def _load_env():
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _credentials():
    _load_env()
    user = os.environ.get("KONKE_USER", "")
    pwd = os.environ.get("KONKE_PWD", "")
    if not user or not pwd:
        sys.exit("缺少凭据：请设置环境变量 KONKE_USER / KONKE_PWD，或创建 %s" % ENV_FILE)
    return user, pwd


def _save_token(data):
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _load_token():
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


# ---------------- HTTP ----------------
def _headers(home_id=None, token=None):
    h = {
        "appKey": APP_KEY,
        "language": "zh",
        "version": "%s-Android-%s" % (APP_VERSION, APP_VERSION),
        "timeZone": "Asia/Shanghai",
        "Content-Type": "application/json",
    }
    if token:
        h["Authorization"] = token
    if home_id is not None:
        h["homeId"] = str(home_id)
    return h


def _call(method, path, body=None, home_id=None, token=None, query=None):
    base = BASE_ROOT if path.startswith(ROOT_PREFIXES) else BASE
    url = base + path
    if query:
        url += "?" + urllib.parse.urlencode(query)
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=_headers(home_id, token))
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return json.loads(raw)
        except Exception:
            return {"code": e.code, "info": raw[:300]}
    except urllib.error.URLError as e:
        return {"code": -1, "info": "网络错误: %s" % e.reason}


# ---------------- 业务 ----------------
def login():
    user, pwd = _credentials()
    # 2026-12 实测：服务端在 2.9.5 的两字段之外还要求 countryCode / appVersion / appType / regionId
    # （regionId 来自 GET account/region，中国为 "CN"）
    body = {
        "username": user,
        "userPassword": pwd,
        "countryCode": "86",
        "regionId": "CN",
        "appVersion": APP_VERSION,
        "appType": "1",
    }
    r = _call("POST", "account/login", body)
    if r.get("code") != 200:
        sys.exit("登录失败: %s" % r)
    data = r.get("data") or {}
    tok = data.get("userToken") or data.get("UserToken") or data
    token = tok.get("accessToken") or tok.get("AccessToken")
    if not token:
        sys.exit("登录成功但未找到 accessToken，原始返回: %s" % json.dumps(r, ensure_ascii=False)[:600])
    _save_token({"accessToken": token, "userId": tok.get("userId"), "ts": int(time.time())})
    print("登录成功，token 已缓存到 .konke_token.json（不要提交到仓库）")
    return token


def _token():
    t = _load_token().get("accessToken")
    if not t:
        t = login()
    return t


def homes():
    r = _call("GET", "home", token=_token())
    if r.get("code") != 200:
        sys.exit("获取家庭失败: %s" % r)
    return (r.get("data") or {}).get("homeList") or []


def devices(home_id):
    r = _call("GET", "user/device", token=_token(), query={"homeId": home_id})
    if r.get("code") != 200:
        sys.exit("获取设备失败: %s" % r)
    return (r.get("data") or {}).get("userDeviceList") or []


def control(user_device_id, action, extension, home_id):
    """云端控制。action 为 DeviceActionName 枚举名，extension 为 dict。"""
    body = {
        "userDeviceId": int(user_device_id),
        "name": action,
        "extension": extension or {},
        "messageId": str(uuid.uuid4()),
    }
    return _call("POST", "device/action/control", body, home_id=home_id, token=_token())


def turn(user_device_id, on, home_id):
    # 开关：ControlSwitchDialog 中 extension 的 key 为 "turnOnOff"，布尔值
    return control(user_device_id, "TurnOnOff", {"turnOnOff": bool(on)}, home_id)


# ---------------- 各设备类型指令（键名来自 APK smali 静态分析，见《云端控制协议.md》） ----------------
# 空调
AC_WIND_SPEED = {"auto": 0, "low": 2, "mid": 3, "high": 4}
AC_MODE = {"cold": 1, "mode2": 2, "wind": 3, "hot": 4}       # mode2 疑为除湿，待实测
AC_SWING = {"down": 1, "up": 2, "middle": 3, "auto": 4}


def ac_temperature(user_device_id, value, home_id):
    return control(user_device_id, "SetTemperature", {"value": float(value)}, home_id)


def ac_mode(user_device_id, mode, home_id):
    m = AC_MODE.get(mode, mode) if isinstance(mode, str) else mode
    return control(user_device_id, "SetMode", {"mode": int(m)}, home_id)


def ac_wind_speed(user_device_id, speed, home_id):
    s = AC_WIND_SPEED.get(speed, speed) if isinstance(speed, str) else speed
    return control(user_device_id, "SetWindSpeed", {"speed": int(s)}, home_id)


def ac_swing(user_device_id, swing, home_id):
    s = AC_SWING.get(swing, swing) if isinstance(swing, str) else swing
    return control(user_device_id, "SetSwing", {"value": int(s)}, home_id)


# 地暖
def fh_temperature(user_device_id, value, home_id):
    return control(user_device_id, "SetTemperature", {"value": float(value)}, home_id)


def fh_mode(user_device_id, mode, home_id):
    return control(user_device_id, "SetMode", {"mode": int(mode)}, home_id)


# 新风
def fa_mode(user_device_id, mode, home_id):
    return control(user_device_id, "SetMode", {"mode": int(mode)}, home_id)


def fa_speed(user_device_id, speed, home_id):
    return control(user_device_id, "SetWindSpeed", {"speed": int(speed)}, home_id)


# 窗帘 / 窗纱魔方（SetCurtainAngle 的键为 curtainAngle）
def curtain_position(user_device_id, position, home_id):
    return control(user_device_id, "SetPosition", {"position": int(position)}, home_id)


def curtain_angle(user_device_id, angle, home_id):
    return control(user_device_id, "SetCurtainAngle", {"curtainAngle": int(angle)}, home_id)


# 调光灯 / 灯带
def light_brightness(user_device_id, brightness, home_id):
    return control(user_device_id, "SetBrightness", {"brightness": int(brightness)}, home_id)


def light_brightness_ct(user_device_id, brightness, color_temperature, home_id):
    return control(user_device_id, "SetBrightnessColorTemperature",
                   {"brightness": int(brightness), "colorTemperature": int(color_temperature)}, home_id)


def light_ct(user_device_id, color_temperature, home_id):
    return control(user_device_id, "SetColorTemperature", {"colorTemperature": int(color_temperature)}, home_id)


def light_rgb(user_device_id, r, g, b, home_id):
    return control(user_device_id, "SetColor", {"red": int(r), "green": int(g), "blue": int(b)}, home_id)


# 场景（sceneId 来自 GET /api/scene，不是 userDeviceId）
def run_scene(scene_id, home_id):
    return control(scene_id, "ExecuteScene", {"sceneId": int(scene_id)}, home_id)


def device_state(user_device_id, home_id):
    """读取设备当前状态：在设备列表里找该 ID，返回 extension"""
    for d in devices(home_id):
        if str(d.get("userDeviceId")) == str(user_device_id):
            return d.get("extension") or d.get("deviceExtension") or d
    return {"error": "未找到 userDeviceId=%s" % user_device_id}


# ---------------- CLI ----------------
def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == "login":
        login()
    elif cmd == "devices":
        for h in homes():
            hid = h.get("homeId") or h.get("id")
            print("家庭 %s  homeId=%s" % (h.get("homeName") or h.get("name"), hid))
        for d in devices(_home()):
            dev = d.get("device") or {}
            print("%-9s %-12s %-26s room=%s" % (d.get("userDeviceId"), dev.get("cateType") or "",
                                                  d.get("deviceName"), d.get("roomName") or d.get("areaName") or ""))
    elif cmd in ("on", "off"):
        if len(sys.argv) < 3:
            sys.exit("用法: %s %s <userDeviceId>" % (sys.argv[0], cmd))
        r = turn(sys.argv[2], cmd == "on", _home())
        print(json.dumps(r, ensure_ascii=False))
    elif cmd == "raw":
        if len(sys.argv) < 5:
            sys.exit("用法: raw <userDeviceId> <ActionName> '<json>'")
        r = control(sys.argv[2], sys.argv[3], json.loads(sys.argv[4]), _home())
        print(json.dumps(r, ensure_ascii=False))
    elif cmd == "state":
        # 读取状态：python konke_cloud.py state <userDeviceId>
        print(json.dumps(device_state(sys.argv[2], _home()), ensure_ascii=False, indent=2))
    elif cmd in ("ac", "fh", "fa", "light", "curtain"):
        # 分设备类型：python konke_cloud.py <类型> <userDeviceId> <动作> [参数...]
        if len(sys.argv) < 4:
            sys.exit(_usage_types())
        hid, ud, act, args = _home(), sys.argv[2], sys.argv[3], sys.argv[4:]
        table = {
            "ac":      {"temp": lambda: ac_temperature(ud, args[0], hid), "mode": lambda: ac_mode(ud, args[0], hid),
                       "speed": lambda: ac_wind_speed(ud, args[0], hid), "swing": lambda: ac_swing(ud, args[0], hid)},
            "fh":      {"temp": lambda: fh_temperature(ud, args[0], hid), "mode": lambda: fh_mode(ud, args[0], hid)},
            "fa":      {"mode": lambda: fa_mode(ud, args[0], hid), "speed": lambda: fa_speed(ud, args[0], hid)},
            "light":   {"brightness": lambda: light_brightness(ud, args[0], hid),
                        "ct": lambda: light_ct(ud, args[0], hid),
                        "brightness-ct": lambda: light_brightness_ct(ud, args[0], args[1], hid),
                        "rgb": lambda: light_rgb(ud, args[0], args[1], args[2], hid)},
            "curtain": {"position": lambda: curtain_position(ud, args[0], hid), "angle": lambda: curtain_angle(ud, args[0], hid)},
        }
        if act not in table[cmd]:
            sys.exit("未知动作 %s，可选: %s" % (act, ", ".join(table[cmd])))
        print(json.dumps(table[cmd][act](), ensure_ascii=False))
    elif cmd == "scene":
        # 执行场景：python konke_cloud.py scene <sceneId>
        if len(sys.argv) < 3:
            sys.exit("用法: scene <sceneId>")
        print(json.dumps(run_scene(sys.argv[2], _home()), ensure_ascii=False))
    else:
        print(__doc__)


def _home():
    if os.environ.get("KONKE_HOME_ID"):
        return int(os.environ["KONKE_HOME_ID"])
    hs = homes()
    if not hs:
        sys.exit("账号下没有家庭")
    if len(hs) == 1:
        return hs[0].get("homeId") or hs[0].get("id")
    # 多个家庭：默认选设备最多的那个（账号里可能有测试家庭）
    best, best_n = None, -1
    for h in hs:
        hid = h.get("homeId") or h.get("id")
        n = len(devices(hid))
        if n > best_n:
            best, best_n = hid, n
    return best


def _usage_types():
    return ("按设备类型控制（<id> 为 userDeviceId）：\n"
            "  ac <id> temp 26 | mode cold|hot|wind|1-4 | speed auto|low|mid|high | swing down|up|middle|auto\n"
            "  fh <id> temp 30 | mode <int>\n"
            "  fa <id> mode <int> | speed <int>\n"
            "  light <id> brightness 80 | ct 3000 | brightness-ct 80 3000 | rgb 255 200 100\n"
            "  curtain <id> position 50 | angle 45")


if __name__ == "__main__":
    main()
