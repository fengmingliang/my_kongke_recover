<#
  局域网设备消息监测：持续读取网关 /api/status，把发生变化的设备消息连同时间戳写入日志。
  在后台独立运行，不依赖对话。
  用法: pwsh -File lan_monitor.ps1 [-Minutes 30]
  停止: 在同目录新建 lan_monitor.stop 文件
#>
param(
    [string]$Gateway = 'http://127.0.0.1:8080',
    [int]$Minutes = 30,
    [string]$LogFile = "$PSScriptRoot\capture\lan_monitor.log"
)

$stopFile = "$PSScriptRoot\lan_monitor.stop"
New-Item -ItemType Directory -Force -Path (Split-Path $LogFile) | Out-Null

function Write-Log($line) { Add-Content -LiteralPath $LogFile -Value $line -Encoding UTF8 }

$prev = @{}
try {
    foreach ($p in (Invoke-RestMethod -Uri "$Gateway/api/status" -TimeoutSec 3).states.PSObject.Properties) {
        $prev[$p.Name] = ($p.Value | ConvertTo-Json -Compress -Depth 5)
    }
} catch {}

Write-Log ("==== 监测开始 {0}  （只记录非传感器消息；poll 间隔约 0.15 秒） ====" -f (Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))
$sw = [Diagnostics.Stopwatch]::StartNew()
while ($sw.Elapsed.TotalMinutes -lt $Minutes -and -not (Test-Path $stopFile)) {
    try { $st = (Invoke-RestMethod -Uri "$Gateway/api/status" -TimeoutSec 2).states }
    catch { Start-Sleep -Milliseconds 300; continue }
    foreach ($p in $st.PSObject.Properties) {
        $j = ($p.Value | ConvertTo-Json -Compress -Depth 5)
        if ($prev[$p.Name] -ne $j) {
            $op = [regex]::Match($j, '"opcode":"([^"]+)"').Groups[1].Value
            if ($op -notmatch '^SENSOR') {
                $arg = [regex]::Match($j, '"arg":("[^"]*"|\{[^}]*\}|\d+)').Groups[1].Value
                Write-Log ("{0}  节点 {1,-4} {2,-32} {3}" -f (Get-Date).ToString('HH:mm:ss.fff'), $p.Name, $op, $arg)
            }
            $prev[$p.Name] = $j
        }
    }
    Start-Sleep -Milliseconds 150
}
Write-Log ("==== 监测结束 {0} ====" -f (Get-Date).ToString('HH:mm:ss'))
