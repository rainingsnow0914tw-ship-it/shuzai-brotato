# 薯仔試玩：開一份獨立的遊戲（全螢幕、有聲音、自己的存檔）＋薯仔。真的遊戲和存檔都不動。關掉遊戲，薯仔會自己收工。
param([switch]$Quiet, [switch]$Setup, [switch]$NoMic, [switch]$NoGame, [switch]$Trio)          # 考試用：靜音小視窗／不開麥克風／只準備檔案
$ErrorActionPreference = 'Stop'; $H = $PSScriptRoot; $T = Join-Path $H '試玩'; $sv = if ($Quiet) { '考試存檔' } else { '存檔' }          # 考試的存檔分開，不然標題會多一個考官留下的「繼續」
 $game = Join-Path $T 'potato\game'; $ws = Join-Path $game 'abao_mods'          # 模組放遊戲旁邊，由 abao_store.gd 載入，不靠 Steam 訂閱

$mc = if (Test-Path "$H\機器設定.json") { Get-Content "$H\機器設定.json" -Raw -Encoding utf8 | ConvertFrom-Json } else { $null }          # 別台電腦才有（打包.py）
$steam = if ($mc.steam) { $mc.steam } else { 'C:\Program Files (x86)\Steam\steamapps\common\Brotato' }; $py = if ($mc.python) { $mc.python } else { 'python' }
if (Get-Process Brotato -ErrorAction SilentlyContinue) { '土豆兄弟已經開著，先關掉那個再來。'; Start-Sleep 5; exit 1 }
# 上一場的薯仔要先收好工（存錄影、寫小本本，最多十幾秒），不然兩個薯仔會一起講話（12-31 Fable 挑到的）
for ($w = 0; $w -lt 60 -and (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like "*$H\隊友.py*" }); $w++) { if ($w -eq 0) { '上一場還在收工，等一下就好…' }; Start-Sleep 1 }
New-Item -ItemType Directory -Force (Join-Path $T $sv) | Out-Null
if (-not (Test-Path "$game\Brotato.pck") -or (Get-Item "$game\Brotato.pck").Length -ne (Get-Item "$steam\Brotato.pck").Length) { '第一次要準備一下，大約半分鐘…'; if (Test-Path $game) { Remove-Item $game -Recurse -Force }; Copy-Item $steam $game -Recurse }
Set-Content "$game\steam_appid.txt" '1942280' -NoNewline -Encoding ascii
Get-ChildItem (Join-Path $H '裝進遊戲的') -File | Where-Object Name -ne 'override.cfg' | Copy-Item -Destination $game -Force
Copy-Item (Join-Path $H '試玩用\trial_sign.gd'), (Join-Path $H '試玩用\abao_store.gd') $game -Force; New-Item -ItemType Directory -Force $ws | Out-Null
$n = [IO.File]::ReadAllText("$game\sky_notes.gd").Replace('"/Skydive"', '"/Skydive_trial_none"'); [IO.File]::WriteAllText("$game\sky_notes.gd", $n)          # 試玩的紙條留在試玩資料夾，不蓋掉霄的
[IO.File]::WriteAllText("$game\override.cfg", "[autoload]`nModLoaderStore=`"*" + ($game -replace '\\', '/') + "/abao_store.gd`"`nSkyBoot=`"" + ($game -replace '\\', '/') + "/sky_boot.gd`"`nTrialSign=`"" + ($game -replace '\\', '/') + "/trial_sign.gd`"`n")
& $py -X utf8 (Join-Path $H '考試用\mkzip.py') (Join-Path $H '開源_BOTato\改過的') "$ws\Pasha-AutoBattler.zip" | Out-Null
$save = Join-Path $T "$sv\Brotato"
if (-not (Test-Path $save)) { $from = Join-Path $H '存檔備份\Brotato_1231_0222'; if (-not (Test-Path $from)) { $from = Join-Path $env:APPDATA 'Brotato' }; Copy-Item $from $save -Recurse; Get-ChildItem $save -Recurse -Filter 'run_v3*' | Remove-Item -Force }
if ($Quiet) { Get-ChildItem $save -Recurse -Filter 'run_v3*' | Remove-Item -Force }
elseif ($Trio) { Get-ChildItem $save -Recurse -Filter 'run_v3*' | ForEach-Object { $k = Join-Path $T ('沒打完的\' + (Get-Date -Format 'MMdd_HHmmss')); New-Item -ItemType Directory -Force $k | Out-Null; Move-Item $_.FullName $k } }          # 雙人沒打完的那場先收起來：在三人版按「繼續」會只有兩個人、手把也可能不動
foreach ($f in 'abao_order.json', 'abao_moment.json', 'abao_rec.txt', 'abao_say.txt', 'abao_build.json', 'abao_char.txt', 'abao_char_done.txt', 'abao_char3.txt', 'abao_char_done3.txt', 'abao_cover.txt', 'sky_notes.txt') { if (Test-Path (Join-Path $save $f)) { Remove-Item (Join-Path $save $f) } }
if ($NoGame) { '準備好了'; exit 0 }
# 靜音小視窗的考試：掛上考官，把視窗壓在 1280x720，不蓋住玩家的螢幕
if ($Quiet -or $Setup) { if ($Setup) { $env:BOT_SETUP = '1'; $env:BOT_MODE = 'pad1' }; 'bot_boot.gd', 'bot_test.gd', 'dump_items.gd' | ForEach-Object { Copy-Item (Join-Path $H "考試用\$_") $game -Force }; Add-Content "$game\override.cfg" ("BotBoot=`"" + ($game -replace '\\', '/') + "/bot_boot.gd`"") }
Get-ChildItem $save -Recurse -Filter 'settings.json' | ForEach-Object { $j = [IO.File]::ReadAllText($_.FullName) -replace '"fullscreen": *(true|false)', ('"fullscreen":' + $(if ($Quiet) { 'false' } else { 'true' })) -replace '"volume": *\{[^}]*\}', '"volume":{"ambient":0.4,"master":0.9,"music":0.2,"sound":0.4}'; [IO.File]::WriteAllText($_.FullName, $j) }
$env:ABAO_DUO = if ($Trio) { '2' } else { '1' }          # 一人一 AI：鎖兩格，薯仔自己進場、自己選
$old = $env:APPDATA; $env:APPDATA = Join-Path $T $sv
$a = if ($Quiet) { '--audio-driver', 'Dummy', '--windowed', '--resolution', '1280x720', '--position', '20,20' } else { @('--fullscreen') }
$g = Start-Process "$game\Brotato.exe" $a -WorkingDirectory $game -PassThru; $env:APPDATA = $old; Start-Sleep 4
$m = if ($NoMic) { $null } else { Start-Process $py @('-X', 'utf8', "`"$(Join-Path $H '隊友.py')`"", "`"$save`"", '--錄影', '--腦', $(if ($Trio) { '--三人' } else { '--雙人' })) -WorkingDirectory $H -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $T '薯仔.log') -RedirectStandardError (Join-Path $T '薯仔_錯誤.log') }
Set-Content (Join-Path $T '開著.txt') "$($g.Id) $($m.Id)"
'開好了。這是試玩版，進度不會算進真的存檔。關掉遊戲就結束。'; $g.WaitForExit()
if ($m) { if (-not $m.WaitForExit(40000)) { & taskkill /PID $m.Id /T /F | Out-Null } }
if (Test-Path "$T\開著.txt") { Remove-Item "$T\開著.txt" }; '結束了，都收好了。'
