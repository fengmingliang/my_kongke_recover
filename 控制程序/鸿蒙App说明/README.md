# KonkeHome · 鸿蒙原生控制 App（v1 局域网直连版）

## 架构

```
App(ArkTS) ──HTTP──▶ Pi网关(konke_gateway.py) ──TCP 5000──▶ CCU
     │                    │
     └── 与网页版同一套接口     └── 状态推送缓存，App 每 5 秒拉取
         /api/status
         /api/control
```

装了 Tailscale 后，App 的局域网代码出门照常工作（虚拟网卡透明代理），
无需为远程单独开发中继。

## 使用步骤

1. **装 DevEco Studio**（5.0+，仅 Windows/Mac）：华为开发者官网下载
2. **注册开发者账号并实名**：免费个人账号即可（侧载签名需要）
3. **新建工程**：File → New → Create Project → Application → Empty Ability
   - Project name: `KonkeHome`
   - Bundle name: `com.fml.konkehome`
   - Compile SDK: API 12+（5.0）
   - Model: Stage
4. **替换/添加本目录文件**（对应工程内路径）：

| 本目录文件 | 放到工程里的位置 |
|---|---|
| `module.json5` | `entry/src/main/module.json5`（整文件替换） |
| `EntryAbility.ets` | `entry/src/main/ets/entryability/EntryAbility.ets`（替换） |
| `pages/Index.ets` | `entry/src/main/ets/pages/Index.ets`（替换） |
| `net/GatewayApi.ets` | `entry/src/main/ets/net/GatewayApi.ets`（新建 net 目录） |
| `model/Devices.ets` | `entry/src/main/ets/model/Devices.ets`（新建 model 目录） |

5. **改网关地址**：`net/GatewayApi.ets` 顶部 `baseUrl` 改成树莓派的局域网 IP
   （如 `http://192.168.1.23:8080`）。App 内右上角 ⚙ 也可临时改。
6. **签名运行**：File → Project Structure → Signing Configs → 勾选
   Automatically generate signature（登录华为账号自动签名）→ 点 Run 装到手机
7. **侧载**：build 后的 HAP 可长期使用；升级时重新 Run 即可

## 已实现

- 8 个房间 27 个设备（与网页版 mapping.json 一致），主卧/儿童房待补节点后加入
- 五类设备控制：灯开关、窗帘开/停/关（含联动节点）、空调（模式/温度/风速/开关，
  风机盘管+中央内机联动）、新风（开关+三档风速）、地暖（开关+调温）
- 状态每 5 秒同步 CCU 推送，显示真实开关/温度/室温
- 连接状态徽标 + 可改网关地址

## v2 规划

- App 内嵌 Konke TCP 协议（`!{JSON}$` 帧，直连 CCU，脱离网关）
- 场景一键执行（回家/离家/晚安）
- 主卧、儿童房补全
