extends "res://singletons/input_service.gd"
# The base InputService force-hides the mouse in any co-op run with >1 player
# (it assumes co-op == gamepad twin-stick). But when player 1 is the only human
# and every other slot is a bot (F1-added bots), P1 still plays with the mouse,
# so the cursor must stay visible. We let the base logic run, then override the
# mouse mode back to VISIBLE for that specific case.


func _input(event: InputEvent) -> void:
	pass   # [阿寶改 12-31] 拿掉 ._input(event)：Godot 3 自己會叫原本那層，再叫就跑兩遍
	if _only_p1_is_human():
		Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)


# Per-event handling alone leaves a window where the cursor is hidden (e.g. right
# after F1, or while cycling slots with the keyboard). Re-assert visibility every
# frame while a lone human is commanding an all-bot team, so it never vanishes.
# [阿寶改 12-31] 搖桿回到中間（或換方向）就算新的一推，一推一定走一格，撥多快都算；同一推裡的抖動、放手回彈不算。
# 不看時間：規定兩下要隔多久，撥得快的人會被吃掉。
var stick_push = 0            # 第幾推
var _stick_dir = Vector2.ZERO
func _process(delta: float) -> void:
	var v = Vector2(Input.get_joy_axis(0, 0), Input.get_joy_axis(0, 1))
	var big = max(abs(v.x), abs(v.y))
	if big < 0.4:
		_stick_dir = Vector2.ZERO
	elif big > 0.5:
		var d = Vector2(sign(v.x), 0) if abs(v.x) >= abs(v.y) else Vector2(0, sign(v.y))
		if _stick_dir == Vector2.ZERO or (big > 0.75 and d == -_stick_dir) or (big > 0.75 and d != _stick_dir and min(abs(v.x), abs(v.y)) < 0.4):
			_stick_dir = d
			stick_push += 1
	pass   # [阿寶改 12-31] 拿掉 ._process(delta)：Godot 3 自己會叫原本那層，再叫就跑兩遍
	if _only_p1_is_human() and Input.get_mouse_mode() == Input.MOUSE_MODE_HIDDEN:
		Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)


# True when this is a co-op run with 2+ players and every slot other than
# player 1 is a bot -- i.e. a lone human commanding an all-bot team.
func _only_p1_is_human() -> bool:
	if not RunData.is_coop_run:
		return false
	var count = RunData.get_player_count()
	if count < 2:
		return false
	var coop = get_node_or_null("/root/CoopService")
	if coop == null:
		return false
	for i in range(1, count):
		if i >= coop.is_bot_by_index.size() or not coop.is_bot_by_index[i]:
			return false
	return true
