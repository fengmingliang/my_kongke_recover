<#
  场景回放测试：3S熄灯睡觉 + 5 秒后开灯
  用法: pwsh -File scene_replay_test.ps1 [-AfterOnNodes '16,49'] [-Mode broadcast|each] [-DryRun]
  通过本机网关 /api/control 下发；设备编号来自 mapping.json（2026-12-15 实抓）
#>
param(
    [string]$Gateway = 'http://127.0.0.1:8080',
    [string]$AfterOnNodes = '16',  # 步骤 2 要打开的设备编号，多个用逗号分隔，如 '16,49'
    [ValidateSet('broadcast', 'each')][string]$Mode = 'broadcast',   # 关灯方式：广播 / 逐盏对照
    [ValidateSet('sleep', 'away')][string]$Scene = 'sleep',          # sleep=只关灯；away=关灯+关灯带（2026-12-23 实抓）
    [switch]$DryRun
)

# 局域网编号 -> (房间, 名称)，均为灯类开关
$lights = [ordered]@{
    '33' = @('客厅', '主灯');     '34' = @('客厅', '筒灯');     '35' = @('客厅', '灯带')
    '46' = @('次卧', '主灯');     '47' = @('次卧', '筒灯')
    '12' = @('多功能区', '主灯'); '13' = @('多功能区', '筒灯')
    '5'  = @('餐厅', '主灯');     '10' = @('厨房', '筒灯')
    '6'  = @('玄关', '灯带');     '4'  = @('玄关', '筒灯')
    '20' = @('次卫', '水池灯带'); '19' = @('次卫', '水池镜前灯'); '18' = @('次卫', '卫生间灯带')
    '57' = @('主卫', '灯带');     '56' = @('主卫', '筒灯')
    '16' = @('儿童房', '主灯');   '15' = @('儿童房', '筒灯')
    # 主卧：2026-12-23 晚实抓确认；53/54 为双控节点，跟随 51/49 联动，不单独下发
    '49' = @('主卧', '主灯');     '50' = @('主卧', '筒灯');     '51' = @('主卧', '灯带')
}

function Get-States {
    try { return (Invoke-RestMethod -Uri "$Gateway/api/status" -TimeoutSec 5).states }
    catch { return $null }
}

function Send-Ctl($nodeid, $action) {
    if ($DryRun) { return [pscustomobject]@{ node = $nodeid; action = $action; status = 'dry-run'; ms = 0 } }
    $sw = [Diagnostics.Stopwatch]::StartNew()
    try {
        $body = @{ nodeid = "$nodeid"; action = $action } | ConvertTo-Json -Compress
        $r = Invoke-RestMethod -Uri "$Gateway/api/control" -Method Post `
                -ContentType 'application/json; charset=utf-8' -Body $body -TimeoutSec 10
        $status = "$($r.status) $(if ($r.message) { $r.message })".Trim()
    } catch { $status = "请求失败: $($_.Exception.Message)" }
    return [pscustomobject]@{ node = $nodeid; action = $action; status = $status; ms = $sw.ElapsedMilliseconds }
}

function Send-Raw($frame) {
    if ($DryRun) { return [pscustomobject]@{ status = 'dry-run'; ms = 0 } }
    $sw = [Diagnostics.Stopwatch]::StartNew()
    try {
        $r = Invoke-RestMethod -Uri "$Gateway/api/control" -Method Post `
                -ContentType 'application/json; charset=utf-8' -Body ($frame | ConvertTo-Json -Compress) -TimeoutSec 10
        $status = "$($r.status) $(if ($r.message) { $r.message })".Trim()
    } catch { $status = "请求失败: $($_.Exception.Message)" }
    return [pscustomobject]@{ status = $status; ms = $sw.ElapsedMilliseconds }
}

$st = Get-States
if (-not $st) { throw "网关 $Gateway 不可用，请先启动 konke_gateway.py" }

$before = @($st.PSObject.Properties.Name)
$t0 = Get-Date
"开始时间: $($t0.ToString('HH:mm:ss.fff'))   DryRun=$DryRun"

# ---- 步骤 1：延迟 3 秒，全屋灯关闭 ----
Start-Sleep -Seconds 3
$e1 = [math]::Round(((Get-Date) - $t0).TotalSeconds, 2)
if ($Mode -eq 'broadcast') {
    # 与官方场景相同：一条广播指令关全屋的灯（2026-12-23 抓到并验证）
    "--- 步骤 1：延迟 3 秒后广播关闭全屋灯，当前已过 $e1 秒 ---"
    $r = Send-Raw @{ nodeid = '-1'; opcode = 'ALL_LIGHTS_OFF'; arg = '-1' }
    "  广播 ALL_LIGHTS_OFF -> {0}  ({1} ms)" -f $r.status, $r.ms
    if ($Scene -eq 'away') {
        $r = Send-Raw @{ nodeid = '-1'; opcode = 'ALL_LEDS_OFF'; arg = '-1' }
        "  广播 ALL_LEDS_OFF（全屋灯带）-> {0}  ({1} ms)" -f $r.status, $r.ms
    }
} else {
    "--- 步骤 1：延迟 3 秒后逐盏关闭全屋灯（共 $($lights.Count) 盏），当前已过 $e1 秒 ---"
    $off = foreach ($id in $lights.Keys) { Send-Ctl $id 'off' }
    $off | ForEach-Object { "{0,4}  [{1}] {2,-6} -> {3}  ({4} ms)" -f $_.node, $lights[$_.node][0], $lights[$_.node][1], $_.status, $_.ms }
}

# ---- 步骤 2：再等 5 秒，开指定灯 ----
Start-Sleep -Seconds 5
$e2 = [math]::Round(((Get-Date) - $t0).TotalSeconds, 2)
"--- 步骤 2：关灯指令发完后再等 5 秒，当前已过 $e2 秒 ---"
foreach ($id in ($AfterOnNodes -split '[,\s]+' | Where-Object { $_ })) {
    $room = $lights["$id"]; $label = if ($room) { "[$($room[0])] $($room[1])" } else { '(未在映射表)' }
    $r = Send-Ctl $id 'on'
    "{0,4}  {1} -> {2}  ({3} ms)" -f $id, $label, $r.status, $r.ms
}

# ---- 记录：关闭全屋灯后新出现上报的设备编号（用于找主卧等未映射设备） ----
Start-Sleep -Seconds 3
$after = Get-States
if ($after) {
    $new = @($after.PSObject.Properties.Name) | Where-Object { $_ -notin $before }
    "--- 关灯期间新出现上报的设备编号（不在映射表里的需人工确认归属） ---"
    if ($new) {
        foreach ($n in $new) {
            $known = if ($lights.Contains("$n")) { "$($lights[$n][0]) $($lights[$n][1])" } else { '未知设备' }
            $s = ($after.$n | ConvertTo-Json -Compress -Depth 4)
            "  节点 {0,-4} {1,-12} {2}" -f $n, $known, $s.Substring(0, [Math]::Min(120, $s.Length))
        }
    } else { "  无" }
}
"结束时间: $((Get-Date).ToString('HH:mm:ss'))"
