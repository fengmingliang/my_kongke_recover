# 控客云协议监听 —— 一键启动
# 用法：右键「使用 PowerShell 运行」，或在终端执行：  pwsh -File D:\KKZN\home-gateway\start_sniffer.ps1
#
# 手机端设置（每一步都需要）：
#   1. 手机和电脑连同一个 Wi-Fi
#   2. 手机 Wi-Fi 高级设置 → 代理 → 手动 → 服务器填下面打印的本机 IP，端口 8081
#      （8080 留给网关 konke_gateway.py，两者可同时运行）
#   3. 手机浏览器打开 http://mitm.it → 下载 Android 证书 → 设置里安装（"从存储设备安装/CA 证书"）
#   4. 若 App 报网络错误、本窗口出现 "Client TLS handshake failed"：
#      说明 App（targetSdk 33）不信任用户证书，需要给 APK 打补丁后安装，见 README 补丁方案。
#   5. 打开采客 App，先刷新一次设备列表（脚本借此学习 ID→名称），再控制设备
#      终端会用 ★ 标出每条控制指令；抓到的内容同时写入 .\capture\
#   6. 结束：Ctrl+C，手机代理改回"无"

$ErrorActionPreference = 'Continue'
$py = 'C:\Users\<用户名>\AppData\Local\Doubao\User Data\sandbox_runtime\bases\<运行环境编号>\python'
$mitmdump = "$py\Scripts\mitmdump.exe"
$addon = Join-Path $PSScriptRoot 'konke_sniffer.py'
$port = 8081

if (-not (Test-Path $mitmdump)) { Write-Host "未找到 mitmdump，请先执行: python -m pip install mitmproxy"; exit 1 }

$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -like '192.168.*' -or $_.IPAddress -like '10.*' } | Select-Object -First 1).IPAddress

# 防火墙：本机已有允许 python.exe 入站的规则，通常无需新增。若手机连不上再手动放行 TCP $port
$rule = Get-NetFirewallRule -DisplayName 'KonkeSniffer8080' -ErrorAction SilentlyContinue
if (-not $rule) {
    try {
        New-NetFirewallRule -DisplayName 'KonkeSniffer8080' -Direction Inbound -Protocol TCP -LocalPort $port -Action Allow -Profile Private -ErrorAction Stop | Out-Null
        Write-Host "已添加防火墙规则，允许局域网访问 $port" -ForegroundColor Green
    } catch { Write-Host "防火墙规则未添加（无管理员权限）。若手机连不上，请手动放行 TCP $port" -ForegroundColor Yellow }
}

Write-Host ""
Write-Host "================ 控客云协议监听 ================" -ForegroundColor Cyan
Write-Host " 本机 IP : $ip        代理端口 : $port"
Write-Host " 手机代理: $ip  :  $port   证书下载: http://mitm.it"
Write-Host " 输出文件: $PSScriptRoot\capture\konke_capture.log"
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host ""

& $mitmdump -s $addon --listen-host 0.0.0.0 --listen-port $port --set block_global=false --set ssl_insecure=true --set termlog_verbosity=warn
