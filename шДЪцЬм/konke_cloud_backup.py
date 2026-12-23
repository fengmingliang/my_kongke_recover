#!/usr/bin/env python3
"""
云端数据备份 —— 趁控客云可用，把家庭元数据和场景定义导出到本地。
用法：python konke_cloud_backup.py [homeId]
输出：D:/KKZN/home-gateway/cloud_backup/<日期>/*.json + 清单.md
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import konke_cloud as k  # noqa: E402

OUT_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloud_backup")


def dump(out_dir, name, data):
    path = os.path.join(out_dir, name + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return path


def main():
    hid = int(sys.argv[1]) if len(sys.argv) > 1 else k._home()
    t = k._token()
    out_dir = os.path.join(OUT_ROOT, time.strftime("%Y-%m-%d"))
    os.makedirs(out_dir, exist_ok=True)

    def get(path):
        r = k._call("GET", path, token=t, home_id=hid, query={"homeId": hid})
        if r.get("code") != 200:
            sys.exit("%s 获取失败: %s" % (path, r))
        return r.get("data")

    home = next((h for h in k._call("GET", "home", token=t)["data"]["homeList"]
                 if h.get("homeId") == hid), None)
    area = get("home/area")
    room = get("home/room")
    dev = get("user/device")
    scene = get("scene")

    dump(out_dir, "home", home)
    dump(out_dir, "area", area)
    dump(out_dir, "room", room)
    dump(out_dir, "device", dev)
    dump(out_dir, "scene", scene)

    # 设备精简表：后续做 LAN 映射和自写 App 的初始数据
    slim = []
    for d in dev.get("userDeviceList", []):
        dv = d.get("device") or {}
        dt = dv.get("deviceType") or {}
        cache_ext = ((d.get("cache") or {}).get("extension")) or {}
        slim.append({
            "userDeviceId": d.get("userDeviceId"),
            "deviceName": d.get("deviceName"),
            "cateType": dv.get("cateType"),
            "typeName": dt.get("typeName"),
            "roomId": d.get("roomId"), "roomName": d.get("roomName"),
            "areaName": d.get("areaName"),
            "nodeId": d.get("nodeId"), "UDID": d.get("UDID"),
            "parentUserDeviceId": d.get("parentUserDeviceId"),
            "gwId": d.get("gwId"),
            "actions": dt.get("actionList"),
            "state": cache_ext,
        })
    dump(out_dir, "device_slim", {"homeId": hid, "devices": slim})

    # 场景：把 extension 字符串解析成对象，便于回放
    scenes = []
    for s in scene.get("sceneList", []):
        acts = []
        for a in s.get("actionList", []):
            ext = a.get("extension")
            try:
                ext = json.loads(ext) if isinstance(ext, str) else ext
            except Exception:
                pass
            ud = a.get("userDevice") or {}
            acts.append({"actionType": a.get("actionType"), "actionName": a.get("actionName"),
                         "delayTime": a.get("delayTime"), "extension": ext, "buttonId": a.get("buttonId"),
                         # 单设备动作（actionType=Device）：目标设备
                         "userDeviceId": a.get("userDeviceId"),
                         "deviceName": ud.get("deviceName"), "nodeId": ud.get("nodeId"), "UDID": ud.get("UDID")})
        # 多控场景（sceneType=MultiControl）：定义在 triggerList 里
        trig = []
        for tr in s.get("triggerList", []):
            ud = tr.get("userDevice") or {}
            trig.append({"triggerType": tr.get("triggerType"), "comparison": tr.get("comparison"),
                         "logic": tr.get("logic"), "userDeviceId": tr.get("userDeviceId"),
                         "deviceName": ud.get("deviceName"), "nodeId": ud.get("nodeId"), "UDID": ud.get("UDID"),
                         "extension": tr.get("extension")})
        scenes.append({"sceneId": s.get("sceneId"), "sceneName": s.get("sceneName"),
                       "sceneType": s.get("sceneType"), "roomName": s.get("roomName"), "sort": s.get("sort"),
                       "triggers": trig, "actions": acts})
    dump(out_dir, "scene_replay", {"homeId": hid, "scenes": scenes})

    # 可读清单
    lines = ["# 控客云数据备份清单", "", "备份时间：%s　家庭：%s（homeId=%s）" % (time.strftime("%Y-%m-%d %H:%M"), home and home.get("homeName"), hid), ""]
    lines += ["## 房间", "", "| 区域 | 房间 | roomId |", "|---|---|---|"]
    for a in area.get("homeAreaList", []):
        for r in a.get("roomList", []):
            lines.append("| %s | %s | %s |" % (a.get("areaName"), r.get("roomName"), r.get("roomId")))
    lines += ["", "## 设备（%d）" % len(slim), "", "| userDeviceId | 名称 | 类型 | 房间 | nodeId | UDID |", "|---|---|---|---|---|---|"]
    for d in slim:
        lines.append("| %s | %s | %s | %s | %s | %s |" % (d["userDeviceId"], d["deviceName"], d["typeName"], d["roomName"], d["nodeId"], d["UDID"]))
    lines += ["", "## 场景（%d）" % len(scenes), ""]
    for s in scenes:
        lines.append("### %s（sceneId=%s，%s）" % (s["sceneName"], s["sceneId"], s["sceneType"]))
        lines.append("")
        if s["actions"]:
            lines.append("| # | 目标 | 动作 | 延迟(s) | 参数 |")
            lines.append("|---|---|---|---|---|")
            for i, a in enumerate(s["actions"], 1):
                target = ("%s（%s）" % (a["deviceName"], a["userDeviceId"])) if a["actionType"] == "Device" \
                    else a["actionType"]
                lines.append("| %d | %s | %s | %s | `%s` |" % (i, target, a["actionName"], a["delayTime"],
                                                            json.dumps(a["extension"], ensure_ascii=False)))
        if s["triggers"]:
            lines.append("触发条件（%s）：" % " / ".join(sorted({t["logic"] or "" for t in s["triggers"]})))
            lines.append("")
            lines.append("| 设备 | userDeviceId | 比较 | 参数 |")
            lines.append("|---|---|---|---|")
            for t in s["triggers"]:
                lines.append("| %s | %s | %s | `%s` |" % (t["deviceName"], t["userDeviceId"], t["comparison"],
                                                        json.dumps(t["extension"], ensure_ascii=False)))
        lines.append("")
    with open(os.path.join(out_dir, "清单.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("备份完成 ->", out_dir)
    print("  房间 %d 个，设备 %d 个，场景 %d 个（共 %d 步动作）" % (
        len(room.get("roomList", [])), len(slim), len(scenes), sum(len(s["actions"]) for s in scenes)))
    types = sorted({a["actionType"] for s in scenes for a in s["actions"]})
    print("  场景动作类别:", ", ".join(types))


if __name__ == "__main__":
    main()
