extends Node
# 考試開門：晚 5 秒才放考官進來（太早碰遊戲的東西會閃退）
var _t = 0.0
func _process(delta):
	_t += delta
	if _t < 5.0: return
	set_process(false)
	var n = load(get_script().resource_path.get_base_dir() + "/bot_test.gd").new()
	n.name = "BotTest"
	get_tree().root.add_child(n)
