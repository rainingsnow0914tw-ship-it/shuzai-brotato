# 只關「開始試玩」開的那兩個，別的都不碰。
$f = Join-Path $PSScriptRoot '試玩\開著.txt'
if (-not (Test-Path $f)) { '沒有開著的試玩。'; Start-Sleep 3; exit }
$g, $m = (Get-Content $f) -split ' '
$p = Get-Process -Id $g -ErrorAction SilentlyContinue
if ($p -and $p.Path -like "$PSScriptRoot*") { $p.CloseMainWindow() | Out-Null; if (-not $p.WaitForExit(8000)) { $p.Kill() } }
if ($m) { $q = Get-CimInstance Win32_Process -Filter "ProcessId=$m"; if ($q -and $q.CommandLine -like '*隊友.py*') { try { Wait-Process -Id $m -Timeout 25 -ErrorAction Stop } catch { & taskkill /PID $m /T /F | Out-Null } } }
try { Remove-Item $f -ErrorAction Stop } catch {}; '關好了。'; Start-Sleep 2
