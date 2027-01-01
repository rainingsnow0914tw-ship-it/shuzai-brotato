extends "res://ui/menus/global/focus_emulator.gd"
const Coop = preload("res://mods-unpacked/Pasha-AutoBattler/extensions/ui/menus/run/coop_mouse_select.gd")


# A plain solo run (not a co-op run -- no F1 bots, no other humans) must not route input
# through the co-op FocusEmulator at all. Vanilla leaves this emulator dormant in solo
# (connected_players is empty, so _device stays -1); but the mod populates connected_players
# via the device-add on the select screens, which activates it. An active emulator then
# swallows the lone human's non-whitelisted keys in the shop -- ui_ban is whitelisted, but
# ui_select ('e' / lock) is not, which is why ban worked and lock didn't -- and hijacks the
# mouse's focus. So in a solo run, do nothing here and let vanilla Control focus + the shop's
# own input handle everything, exactly as an unmodded game does.
# [阿寶改 12-31] 原本這裡有一個 _input 又呼叫一次 ._input()。Godot 3 會自動把每一層的 _input 都叫一遍，再叫一次就變兩遍：
# 推一下走兩格。整個拿掉，讓遊戲自己叫一次就好。（不是合作模式時它本來就擋不住，拿掉沒有差別。）


var _dir_ms = 0          # 上一格什麼時候走的
var _push_seen = -1      # 處理過第幾推
var _push_ms = 0         # 這一推什麼時候開始

# Disable "wrong" players from using input
# Process player change action
func _handle_input(event:InputEvent) -> bool:
	# [阿寶改 12-31] 原版一次只准一個人按選單，兩個真人一起玩會卡住。
	# 現在：只有一個真人帶隊友時照原版（TAB 切換）；兩個以上真人時，各按各的，隊友那格誰都按不到。
	var lone = Coop.only_p1_is_human() or CoopService.connected_players.size() < 2
	if not lone and player_index >= 0 and CoopService.is_bot_by_index[player_index]:
		return false
	if lone and player_index != CoopService.current_player_index and not get_tree().current_scene.name == "DifficultySelection":
		return false
		
	# [阿寶改 12-31] 搖桿：新的一推馬上走一格；推著不放，0.5 秒後才連走。十字鍵不管它，照遊戲原本的。
	if CoopService.duo() and event is InputEventAction and event.pressed and OS.get_environment("ABAO_OLDNAV") == "":
		for d in ["ui_left", "ui_right", "ui_up", "ui_down"]:
			if str(event.action).begins_with(d):
				var tilt = max(abs(Input.get_joy_axis(0, 0)), abs(Input.get_joy_axis(0, 1)))
				if tilt < 0.2:
					break          # 十字鍵
				var now = OS.get_ticks_msec()
				if InputService.stick_push != _push_seen:
					_push_seen = InputService.stick_push
					_push_ms = now
				elif tilt < 0.6 or now - _push_ms < 500 or now - _dir_ms < 110:
					return true
				_dir_ms = now
				break
	if CoopService.duo() and event is InputEventJoypadMotion and event.axis <= 1 and OS.get_environment("ABAO_OLDNAV") == "":
		return true          # 原始的搖桿訊號不直接走，統一等上面那個，才不會走兩格

	if event is InputEventKey and event.pressed:
		if event.scancode == KEY_QUOTELEFT:
			CoopService.current_player_index = (CoopService.current_player_index + 1) % CoopService.connected_players.size()
			if get_tree().current_scene.name == "Main":
				update_player_index()
			return true
		
	var result = ._handle_input(event)
	if result and Utils.is_maybe_action_pressed(event, "ui_accept_%s" % _device):
		if get_tree().current_scene.name == "Main":
			update_player_index()
	return result


# Set all devices to the main player's device
func _on_connected_players_updated(connected_players:Array)->void :
	._on_connected_players_updated(connected_players)
	if CoopService.main_player_device == -1:
		CoopService.main_player_device = _device
		CoopService.main_player_index = player_index
	elif CoopService.is_bot_by_index[player_index] or player_index == -1:
		# TODO explains the player_index == -1 check that seems to be load-bearing
		_device = CoopService.main_player_device


# Enable the player change action to bypass is_coop_ui_action check
func _is_coop_ui_action(event:InputEvent)->bool:
	if event is InputEventKey and event.pressed:
		if event.scancode == KEY_QUOTELEFT:
			return true
	return ._is_coop_ui_action(event)


# After hitting accept, the focus controller might no longer accept input,
# In crement the current player to make sure a valid player has focus
func update_player_index() -> void:
	var choosing_players =  $"/root/Main/UI/CoopUpgradesUI"._player_is_choosing
	if not choosing_players[CoopService.current_player_index]:
		for index in choosing_players.size():
			if choosing_players[index]:
				CoopService.current_player_index = index
				return
