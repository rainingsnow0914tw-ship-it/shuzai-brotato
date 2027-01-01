extends "res://ui/menus/run/weapon_selection.gd"
# Mouse-driven co-op weapon selection, matching the character screen (shared logic
# in coop_mouse_select.gd):
#   * Click a player's panel to make that slot active (outlined in its color).
#   * Click a weapon in a player's inventory to pick it for them.
# The weapon screen has one inventory PER player with element signals bound to the
# inventory index, so a mouse pick routes to that column's player.
#
# It also keeps CoopService.listening_for_inputs true: the character screen runs
# with it on, but the weapon screen leaves it off, which makes each
# FocusEmulator._input swallow every mouse click before the weapon buttons or this
# node ever see it. It flips false naturally once all slots have picked.

const Coop = preload("res://mods-unpacked/Pasha-AutoBattler/extensions/ui/menus/run/coop_mouse_select.gd")

const ShopAdvisor = preload("res://mods-unpacked/Pasha-AutoBattler/shopping/shop_advisor.gd")   # [阿寶改 12-31]
var _bot_pick_wait = 0.0   # [阿寶改 12-31]
var _active_outline = null


func _ready() -> void:
	._ready()
	_active_outline = Coop.make_outline()
	add_child(_active_outline)
	Coop.enable_mouse_grid(self, RunData.is_coop_run)
	if RunData.is_coop_run:
		CoopService.listening_for_inputs = not Coop.pad_p1()   # [阿寶改 12-31]
		if Coop.only_p1_is_human():
			CoopService.current_player_index = 0   # [阿寶改 12-31] 選角色最後停在隊友那格，不切回來一號手把就按不動


func _input(event: InputEvent) -> void:
	pass   # [阿寶改 12-31] 拿掉 ._input(event)：Godot 3 自己會叫原本那層，再叫就跑兩遍
	if Coop.try_panel_click(self, event):
		get_tree().set_input_as_handled()


func _process(delta: float) -> void:
	pass   # [阿寶改 12-31] 拿掉 ._process(delta)：Godot 3 自己會叫原本那層，再叫就跑兩遍
	Coop.update_outline(self, _active_outline)
	if RunData.is_coop_run and not _all_selected():
		CoopService.listening_for_inputs = not Coop.pad_p1()   # [阿寶改 12-31]
		_bots_pick(delta)   # [阿寶改 12-31]


func _all_selected() -> bool:
	for i in range(RunData.get_player_count()):
		if not _has_player_selected[i]:
			return false
	return true


func _set_base_ui_player_count(count: int, is_coop_run: bool, initialize: bool = false) -> void:
	._set_base_ui_player_count(count, is_coop_run, initialize)
	Coop.enable_mouse_grid(self, is_coop_run)


func _on_element_pressed(element: InventoryElement, inventory_player_index: int) -> void:
	Coop.route_to(element, inventory_player_index)
	._on_element_pressed(element, inventory_player_index)


func _on_element_focused(element: InventoryElement, inventory_player_index: int, displayPanelData: bool = true) -> void:
	# With bots present, a hover must not wipe an already-confirmed weapon: the base
	# focus handler unconditionally nulls _player_weapons[pi] and clears the selection.
	# Skip it for a slot that has already chosen -- a click still changes the pick.
	if Coop.only_p1_is_human():
		var pi = FocusEmulatorSignal.get_player_index(element)
		if pi >= 0 and pi < _player_weapons.size() and _player_weapons[pi] != null:
			return
	Coop.route_to(element, inventory_player_index)
	._on_element_focused(element, inventory_player_index, displayPanelData)

# [阿寶改 12-31] 兩個以上真人用手把時，滑鼠點不到隊友的武器，會卡住開不了局。
# 真人都選好以後，隊友自己挑：照它買武器用的分數，選最高分那把。
func _bots_pick(delta: float) -> void:
	if Coop.only_p1_is_human() and CoopService.connected_players[0][0] == 7 and not CoopService.duo():
		return    # 一個真人用鍵盤滑鼠（裝置 7）帶隊友：照原版，用滑鼠幫它選
	for i in range(RunData.get_player_count()):
		if not CoopService.is_bot_by_index[i] and not _has_player_selected[i]:
			return
	_bot_pick_wait += delta
	if _bot_pick_wait < 0.5:
		return
	_bot_pick_wait = 0.0
	for i in range(RunData.get_player_count()):
		if not CoopService.is_bot_by_index[i] or _has_player_selected[i]:
			continue
		var c = RunData.get_player_character(i)
		var plan = ShopAdvisor.get_plan(c.my_id if c != null else "")
		var best = null
		var best_score = -1.0e9
		for e in _get_inventories()[i].get_children():
			if not (e is InventoryElement) or not (e.item is WeaponData):
				continue
			var sc = ShopAdvisor.score_weapon(e.item, plan, i)
			if sc > best_score:
				best_score = sc
				best = e
		if best != null:
			_on_element_pressed(best, i)
		return
