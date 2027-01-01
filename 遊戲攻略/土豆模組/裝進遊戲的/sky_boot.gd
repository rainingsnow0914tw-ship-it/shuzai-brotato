extends Node
# 開門的：等遊戲和其他模組都開好，才把真正的紙條程式放進來。這裡不可以提到遊戲自己的東西（RunData、Utils…），
# 不然會搶在工作坊模組前面把它們叫起來，遊戲一開就閃退（12-31 考出來的）。
var _t = 0.0

func _process(delta):
	_t += delta
	if _t < 4.0 or get_tree().current_scene == null:
		return
	set_process(false)
	var s = load(get_script().resource_path.get_base_dir() + "/sky_notes.gd")
	if s != null and s.can_instance():
		var n = s.new()
		n.name = "SkyNotes"
		get_tree().root.add_child(n)
