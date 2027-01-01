extends "res://ui/menus/run/character_selection.gd"
# Mouse-driven co-op character selection (shared logic in coop_mouse_select.gd):
#   * Click a player's panel to make that slot active (outlined in its color).
#   * Click a character in the grid to pick it for the active slot.
#   * Each bot slot's panel carries its own AUTO-SHOP toggle (shopping + level-ups),
#     bound to CoopService.autoshop_by_index[slot], default on.

const Coop = preload("res://mods-unpacked/Pasha-AutoBattler/extensions/ui/menus/run/coop_mouse_select.gd")

var _active_outline = null
var _panel_toggles: Array = []   # one AUTO-SHOP CheckButton per panel/slot


func _ready() -> void:
	pass   # [阿寶改 12-31] 拿掉 ._ready()：會跑兩遍，隨機地圖的籤多一支假的「地圖 3」，抽到就只剩危險 0 可以選
	for i in [1, 2, 3]:   # [阿寶改 12-31]
		Directory.new().remove(_duo_file("abao_char_done", i))
	_active_outline = Coop.make_outline()
	add_child(_active_outline)
	_build_panel_toggles()
	if not CoopService.is_connected("connected_players_updated", self, "_on_players_updated_autoshop"):
		var _e = CoopService.connect("connected_players_updated", self, "_on_players_updated_autoshop")
	_refresh_panel_toggles()


func _input(event: InputEvent) -> void:
	pass   # [阿寶改 12-31] 拿掉 ._input(event)：Godot 3 自己會叫原本那層，再叫就跑兩遍
	# Select the player whose panel was clicked, but do NOT consume the event -- the
	# panel now hosts an AUTO-SHOP CheckButton that must still receive the click.
	Coop.try_panel_click(self, event)


func _process(delta: float) -> void:
	pass   # [阿寶改 12-31] 拿掉 ._process(delta)：Godot 3 自己會叫原本那層，再叫就跑兩遍
	Coop.update_outline(self, _active_outline)
	if CoopService.duo():
		_duo(delta)


# [阿寶改 12-31] 一人一 AI：真人加入後隊友自己進來；真人選好角色，隊友自己選自己的。真人的手把從頭到尾只管自己那格。
var _duo_wait = 0.0
var _duo_opened = false
func _duo(delta: float) -> void:
	if not RunData.is_coop_run and not _duo_opened:          # 進來就自動打開「合作」，不用自己找
		_duo_wait += delta
		if _duo_wait > 0.7:
			_duo_wait = 0.0
			_duo_opened = true
			_coop_button.pressed = true
			printerr("BOTLOG DUO coop on " + str(RunData.is_coop_run))
		return
	if RunData.is_coop_run and CoopService.connected_players.empty() and _duo_opened and Input.get_connected_joypads().size() > 0:
		_duo_wait += delta          # 有接手把就自動加入一號，不用按住 A（6＝第一支手把）
		if _duo_wait > 0.6 and not _duo_joined:
			_duo_wait = 0.0
			_duo_joined = true
			CoopService._add_player(CoopService.GAMEPAD_REMAPPED_DEVICE_ID, CoopService.PlayerType.GAMEPAD_XBOX)
			printerr("BOTLOG DUO human joined " + str(CoopService.connected_players))
		return
	if not RunData.is_coop_run or CoopService.connected_players.empty() or CoopService.main_player_device == -1:
		_duo_wait = 0.0
		return
	_duo_wait += delta
	if _duo_wait < 1.0:
		return
	_duo_wait = 0.0
	var n = CoopService.connected_players.size()
	if n < 1 + CoopService.partners():          # 隊友一個一個進來
		CoopService.is_bot_by_index[n] = true
		CoopService._add_player(n, CoopService.PlayerType.KEYBOARD_AND_MOUSE)
		CoopService.current_player_index = 0
		printerr("BOTLOG DUO bot joined " + str(n) + " " + str(CoopService.connected_players))
		return
	if _player_characters.size() < n:
		return
	for i in range(1, n):
		if _duo_pick(i):          # 一秒選一個
			return


# 第幾格的檔案：第 2 格（薯仔）沿用原本的檔名，第 3 格（Jimmy）檔名加 3
func _duo_file(name_: String, i: int) -> String:
	return "user://" + name_ + ("" if i == 1 else str(i + 1)) + ".txt"


func _duo_pick(bi: int) -> bool:
	var want = _duo_want(bi)          # 他嘴巴說要玩哪個，就真的選哪個；可以比一號先選
	if want == "" and (_player_characters[0] == null or _player_characters[bi] != null):
		return false
	var pick = null
	var rnd = null
	var inv = _get_inventories()          # 選角色是大家共用一排，不一定有第二排
	for e in inv[bi if inv.size() > bi and inv[bi] != null else 0].get_children():
		if not (e is InventoryElement):
			continue
		if e.is_random:
			rnd = e
		elif want != "" and e.item != null and e.item.my_id == want and not e.item.get("is_locked"):
			pick = e
	if pick == null and want != "":          # 說了要玩，可是還沒解鎖：老實回報，讓他改選，不要偷偷抽一個
		var lf = File.new()
		if lf.open(_duo_file("abao_char_done", bi), File.WRITE) == OK:
			lf.store_string("LOCKED:" + want)
			lf.close()
		printerr("BOTLOG DUO locked p" + str(bi + 1) + " " + want)
		return true
	if pick == null:          # 沒說要玩哪個：按遊戲自己的「隨機」
		if _player_characters[0] == null:
			return false
		pick = rnd
	if pick == null:
		return false
	CoopService.current_player_index = bi
	_on_element_pressed(pick, bi)
	CoopService.current_player_index = 0
	var got = str(_player_characters[bi].my_id) if _player_characters[bi] != null else ""
	printerr("BOTLOG DUO p" + str(bi + 1) + " want=" + want + " picked=" + got)
	var f = File.new()
	if f.open(_duo_file("abao_char_done", bi), File.WRITE) == OK:
		f.store_string(got)
		f.close()
	return true


var _duo_joined = false
func _duo_want(bi: int) -> String:
	var f = File.new()
	var fn = _duo_file("abao_char", bi)
	if not f.file_exists(fn) or f.open(fn, File.READ) != OK:
		return ""
	var t = f.get_as_text().strip_edges()
	f.close()
	Directory.new().remove(fn)
	return t


func _set_base_ui_player_count(count: int, is_coop_run: bool, initialize: bool = false) -> void:
	._set_base_ui_player_count(count, is_coop_run, initialize)
	Coop.enable_mouse_grid(self, is_coop_run)
	_refresh_panel_toggles()


func _on_element_pressed(element: InventoryElement, _inventory_player_index: int) -> void:
	Coop.route_to(element, CoopService.current_player_index)
	._on_element_pressed(element, _inventory_player_index)
	# [阿寶改 12-31] 這一格選好了，自動跳到還沒選的那一格，手把玩家才不會以為卡住。
	if Coop.only_p1_is_human() and not CoopService.duo():
		var cur = CoopService.current_player_index
		if cur < _player_characters.size() and _player_characters[cur] != null:
			for i in range(RunData.get_player_count()):
				if _player_characters[i] == null:
					Coop.select_slot(self, i)
					break


func _on_element_focused(element: InventoryElement, inventory_player_index: int, displayPanelData: bool = true) -> void:
	# With bots present, don't let a hover disturb an already-confirmed character (a
	# click still changes it). The base clears only when nothing is confirmed, but
	# skip it outright here so the confirmed slot's highlight/panel stay put.
	if Coop.only_p1_is_human():
		var pi = FocusEmulatorSignal.get_player_index(element)
		if pi >= 0 and pi < _player_characters.size() and _player_characters[pi] != null:
			return
	Coop.route_to(element, CoopService.current_player_index)
	._on_element_focused(element, inventory_player_index, displayPanelData)


# --- Per-bot AUTO-SHOP toggle, hosted inside each player's panel --------------

func _build_panel_toggles() -> void:
	if not _panel_toggles.empty():
		return
	var panels = _get_panels()
	for i in range(panels.size()):
		var toggle = _make_toggle(i)
		_panel_toggles.append(toggle)
		var panel = panels[i]
		if toggle == null or panel == null:
			continue
		# Drop a labeled row into the panel's content column, at the top so it never
		# fights the character visual (which expands to fill the rest). The row's
		# visibility is what we show/hide; the switch inside stays visible.
		var host = panel.get_node("vboxContainer") if panel.has_node("vboxContainer") else panel
		var row = HBoxContainer.new()
		row.alignment = BoxContainer.ALIGN_CENTER
		row.visible = false
		var label = Label.new()
		label.text = "Auto-shop"
		row.add_child(label)
		row.add_child(toggle)
		host.add_child(row)
		host.move_child(row, 0)


func _make_toggle(slot: int) -> CheckButton:
	var toggle = CheckButton.new()
	toggle.focus_mode = Control.FOCUS_NONE   # keep it out of the co-op focus chain
	toggle.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var _e = toggle.connect("toggled", self, "_on_panel_toggle_toggled", [slot])
	return toggle


func _on_players_updated_autoshop(_connected_players) -> void:
	_refresh_panel_toggles()


# Show the toggle only on connected bot slots, reflecting the slot's setting.
func _refresh_panel_toggles() -> void:
	var count = RunData.get_player_count()
	for i in range(_panel_toggles.size()):
		var toggle = _panel_toggles[i]
		if toggle == null:
			continue
		var is_bot = i < CoopService.is_bot_by_index.size() and CoopService.is_bot_by_index[i]
		var show = RunData.is_coop_run and is_bot and i < count
		if toggle.get_parent() != null:
			toggle.get_parent().visible = show   # the labeled row
		if show and i < CoopService.autoshop_by_index.size():
			toggle.pressed = CoopService.autoshop_by_index[i]


func _on_panel_toggle_toggled(button_pressed: bool, slot: int) -> void:
	if slot < CoopService.autoshop_by_index.size():
		CoopService.autoshop_by_index[slot] = button_pressed
