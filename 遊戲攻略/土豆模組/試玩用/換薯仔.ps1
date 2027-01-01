# 遊戲不關，只把薯仔換成新的（改了 隊友.py 以後用）
$H = Split-Path $PSScriptRoot; $T = Join-Path $H '試玩'; $save = Join-Path $T '存檔\Brotato'
# 先只關他的耳朵：他會自己收工，把小本本和錄影（含薯仔的聲音）存好才走。直接砍掉會少了他的聲音（12-31 早上那幾段就是這樣沒的）
$all = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Select-Object ProcessId, ParentProcessId, CommandLine
$old = $all | Where-Object { $_.CommandLine -like "*$H\隊友.py*" }
$all | Where-Object { $_.CommandLine -like "*$H\土豆耳朵.py*" } | ForEach-Object { & taskkill /PID $_.ProcessId /T /F | Out-Null }
$old | ForEach-Object { try { Wait-Process -Id $_.ProcessId -Timeout 45 -ErrorAction Stop; '舊的收好工了' } catch { if (Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue) { & taskkill /PID $_.ProcessId /T /F | Out-Null; '舊的等太久，硬關了' } } }
$mc = if (Test-Path "$H\機器設定.json") { Get-Content "$H\機器設定.json" -Raw -Encoding utf8 | ConvertFrom-Json } else { $null }; $py = if ($mc.python) { $mc.python } else { 'python' }
$m = Start-Process $py @('-X', 'utf8', "`"$H\隊友.py`"", "`"$save`"", '--錄影', '--腦', '--接手', $(if ($old.CommandLine -match '--三人') { '--三人' } else { '--雙人' })) -WorkingDirectory $H -WindowStyle Hidden -PassThru -RedirectStandardOutput "$T\薯仔2.log" -RedirectStandardError "$T\薯仔2_錯誤.log"
$g = ((Get-Content "$T\開著.txt" -ErrorAction SilentlyContinue) -split ' ')[0]; Set-Content "$T\開著.txt" "$g $($m.Id)"; "換好了 $($m.Id)"
