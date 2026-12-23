<#
  局域网灯光控制测试：响应速度 / 并发 / 快速连发
  只操作指定设备（默认多功能区 12 主灯、13 筒灯），结束后恢复测试前的状态。
  用法: pwsh -File lan_light_test.ps1 [-Nodes '12,13']
#>
param(
    [string]$Gateway = 'http://127.0.0.1:8080',
    [string]$Nodes = '12,13'
)

function Get-States {
    try { return (Invoke-RestMethod -Uri "$Gateway/api/status" -TimeoutSec 5).states } catch { return $null }
}

function Send($nodeid, $action) {
    $sw = [Diagnostics.Stopwatch]::StartNew()
    try {
        $r = Invoke-RestMethod -Uri "$Gateway/api/control" -Method Post `
                -ContentType 'application/json; charset=utf-8' `
                -Body (@{ nodeid = "$nodeid"; action = $action } | ConvertTo-Json -Compress) -TimeoutSec 10
        $ok = ($r.status -eq 'success')
        $msg = "$($r.status) $(if ($r.message) { $r.message })".Trim()
    } catch { $ok = $false; $msg = "请求失败: $($_.Exception.Message)" }
    return [pscustomobject]@{ ok = $ok; msg = $msg; ms = $sw.ElapsedMilliseconds }
}

function Wait-State($nodeid, $expected, $timeoutMs = 5000) {
    # 返回从调用起、到读到指定状态所用的毫秒数；超时返回 -1
    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($sw.ElapsedMilliseconds -lt $timeoutMs) {
        $st = Get-States
        $v = $st."$nodeid"
        if ($v -and $v.opcode -eq 'SWITCH' -and "$($v.arg)" -eq $expected) { return [int]$sw.ElapsedMilliseconds }
        Start-Sleep -Milliseconds 50
    }
    return -1
}

$ids = @($Nodes -split '[,\s]+' | Where-Object { $_ })
$init = Get-States
if (-not $init) { throw "网关 $Gateway 不可用" }
$initial = @{}
foreach ($id in $ids) { $initial[$id] = if ($init."$id".arg -eq 'ON') { 'on' } else { 'off' } }

"设备: $($ids -join ', ')    测试前状态: $(($ids | ForEach-Object { "$_=$($initial[$_])" }) -join '  ')"

# ---- 1. 响应速度 ----
"`n=== 1. 响应速度（指令耗时 / 状态回传耗时） ==="
"{0,-6} {1,-6} {2,-14} {3,-16}" -f '设备', '动作', '主机响应耗时', '状态回传耗时'
foreach ($id in $ids) {
    foreach ($a in 'on', 'off') {
        $exp = $a.ToUpper()
        $r = Send $id $a
        $p = Wait-State $id $exp
        "{0,-6} {1,-6} {2,-14} {3,-16}" -f $id, $a, "$($r.ms) ms $($r.msg)", $(if ($p -ge 0) { "$p ms" } else { '5 秒内未回传' })
        Start-Sleep -Milliseconds 300
    }
}

# ---- 2. 并发控制 ----
"`n=== 2. 同时控制 $($ids.Count) 盏灯 ==="
$handler = [System.Net.Http.HttpClientHandler]::new()
$client = [System.Net.Http.HttpClient]::new($handler)
$client.Timeout = [TimeSpan]::FromSeconds(10)
$sw = [Diagnostics.Stopwatch]::StartNew()
$tasks = foreach ($id in $ids) {
    $content = [System.Net.Http.StringContent]::new((@{ nodeid = "$id"; action = 'on' } | ConvertTo-Json -Compress), [System.Text.Encoding]::UTF8, 'application/json')
    $client.PostAsync("$Gateway/api/control", $content)
}
try { [System.Threading.Tasks.Task]::WaitAll([System.Threading.Tasks.Task[]]$tasks, 10000) | Out-Null } catch {}
$total = $sw.ElapsedMilliseconds
foreach ($t in $tasks) {
    $id = $ids[[array]::IndexOf($tasks, $t)]
    $body = if ($t.IsCompletedSuccessfully) { $t.Result.Content.ReadAsStringAsync().Result } else { "失败: $($t.Exception.Message)" }
    "  设备 $id -> $($body -replace '\s+', ' ')"
}
"  全部返回用时: $total ms"
$client.Dispose()

# ---- 3. 快速连发 ----
"`n=== 3. 快速连发（设备 $($ids[0])：开-关-开-关-开，最后一条为开） ==="
$seq = 'on', 'off', 'on', 'off', 'on'
foreach ($a in $seq) { $r = Send $ids[0] $a; "  $a -> $($r.msg) ($($r.ms) ms)" }
Start-Sleep -Seconds 2
$final = (Get-States)."$($ids[0])".arg
"  2 秒后读到的状态: $final    $(if ($final -eq 'ON') { '与最后一条指令一致' } else { '与最后一条指令不一致' })"

# ---- 恢复 ----
"`n=== 恢复测试前状态 ==="
foreach ($id in $ids) { $r = Send $id $initial[$id]; "  设备 $id -> $($initial[$id]) $($r.msg)" }
