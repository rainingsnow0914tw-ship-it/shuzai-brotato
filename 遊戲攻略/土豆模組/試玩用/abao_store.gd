extends "res://addons/mod_loader/mod_loader_store.gd"
# 薯仔的試玩版只從遊戲旁邊的 abao_mods 資料夾載入模組，不看 Steam 訂閱（5090 那台登入的帳號沒有訂閱，01-01 查到）。
# 只在我們複製出來的那份遊戲生效（override.cfg 指過來），他平常的遊戲不受影響。
func _init() -> void:
	ml_options.steam_workshop_enabled = false
	ml_options.override_path_to_mods = OS.get_executable_path().get_base_dir().plus_file("abao_mods")
	print("BOTLOG MODS from " + ml_options.override_path_to_mods)
