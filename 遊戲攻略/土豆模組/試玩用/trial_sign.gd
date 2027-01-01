extends CanvasLayer
# 試玩版的牌子：標題畫面寫清楚進度不算進真的存檔；在錄他的聲音時，右上角放一個紅點。只畫字，不碰遊戲。
var _t = 0.0
var _tip
var _rec
var _sub          # 薯仔的字幕：先出字，聲音慢一點跟上
var _sub_id = ""
var _sub_left = 0.0
var _sub_t = 0.0
func _ready():
	layer = 90
	pause_mode = Node.PAUSE_MODE_PROCESS
	var font = load("res://resources/fonts/actual/base/font_26.tres") if ResourceLoader.exists("res://resources/fonts/actual/base/font_26.tres") else null
	_tip = _label("試玩版：這裡的進度和解鎖，不會算進你真的存檔。\n按「開始」→ 手把按住 A 加入 → 薯仔會自己進來。選你自己的角色就好。\n跟他講話先叫「薯仔」，他答完可以直接接下去。", font, Color(1, 0.9, 0.4))
	_rec = _label("● 錄畫面和整場聲音（沒開鏡頭）", font, Color(1, 0.25, 0.25))
	var big = load("res://resources/fonts/actual/base/font_40_outline_thick.tres") if ResourceLoader.exists("res://resources/fonts/actual/base/font_40_outline_thick.tres") else font
	if big is DynamicFont:          # 白底不需要黑邊
		big = big.duplicate()
		big.outline_size = 0
	_sub = _label("", big, Color(0.05, 0.2, 0.62))
	_sub.add_color_override("font_outline_modulate", Color(1, 1, 1))
	var bg = StyleBoxFlat.new()
	bg.bg_color = Color(1, 1, 1, 0.95)
	bg.border_color = Color(0.05, 0.2, 0.62)
	bg.set_border_width_all(4)
	bg.set_corner_radius_all(12)
	bg.content_margin_left = 24
	bg.content_margin_right = 24
	bg.content_margin_top = 10
	bg.content_margin_bottom = 12
	_sub.add_stylebox_override("normal", bg)
	_sub.align = Label.ALIGN_CENTER
	_sub.autowrap = true
	var f = File.new()          # 上一場留下的那句不要再秀一次
	if f.open("user://abao_say.txt", File.READ) == OK:
		_sub_id = f.get_line()
		f.close()
func _subtitle(d):
	_sub_left -= d
	_sub_t -= d
	if _sub_left <= 0:
		_sub.visible = false
	if _sub.visible:          # 每一格重新貼齊：寬度固定，高度照字數，永遠貼著下面
		var sz = get_viewport().get_visible_rect().size
		var sc = get_tree().current_scene
		_sub.rect_min_size = Vector2(sz.x * 0.62, 0)
		_sub.rect_size = Vector2(sz.x * 0.62, 0)
		_sub.rect_position = Vector2(sz.x * 0.19, sz.y - _sub.rect_size.y - (190 if sc != null and str(sc.filename).ends_with("shop.tscn") else 60))
	if _sub_t > 0:
		return
	_sub_t = 0.1
	var f = File.new()
	if not f.file_exists("user://abao_say.txt") or f.open("user://abao_say.txt", File.READ) != OK:
		return
	var id = f.get_line()
	var t = f.get_line()
	f.close()
	if id == _sub_id:
		return
	_sub_id = id
	if t == "":
		_sub_left = 0.0
		return
	var jim = t.begins_with("Jimmy｜")          # 三人版：Jimmy 的字用紅色，才分得出誰在講
	_sub.text = t.replace("Jimmy｜", "Jimmy：") if jim else t if t.begins_with("（") else "薯仔：" + t
	_sub.add_color_override("font_color", Color(0.72, 0.08, 0.2) if jim else Color(0.05, 0.2, 0.62))
	_sub_left = max(3.5, t.length() * 0.28 + 2.0)
	_sub.visible = true
	print("BOTLOG SUB " + t)
func _label(t, font, c):
	var l = Label.new()
	l.text = t
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_color_override("font_color", c)
	l.add_color_override("font_outline_modulate", Color.black)
	if font != null:
		l.add_font_override("font", font)
	l.visible = false
	add_child(l)
	return l
func _process(d):
	_subtitle(d)
	_t -= d
	if _t > 0:
		return
	_t = 0.5
	var s = get_tree().current_scene
	var nm = str(s.filename) if s != null else ""
	var size = get_viewport().get_visible_rect().size
	if OS.get_environment("BOT_SETUP") != "" and not nm.ends_with("main.tscn"):
		_tip.text = "程式在幫忙按選單，先不要按任何鍵，等打怪再拿手把 :)"
	var tips = {          # 每一頁寫清楚按哪顆鍵，不會玩的人也走得下去
		"title_screen.tscn": "試玩版，不會動到你真的存檔。\n移到「開始」，按 A。",
		"character_selection.tscn": "左邊第一格是你，第二格是薯仔。\n移到想玩的角色，按 A 確定。\n問他：「薯仔，你想玩什麼？」",
		"weapon_selection.tscn": "挑一把武器，按 A 確定。\n薯仔等你選好就自己選。",
		"difficulty_selection.tscn": "選難度，按 A 開打。\n數字越大越難，新手選 0，老手選 5。",
	}
	var tk = nm.get_file()
	if OS.get_environment("BOT_SETUP") == "" and tips.has(tk):
		_tip.text = tips[tk]
		if OS.get_environment("ABAO_DUO") == "2" and tk == "character_selection.tscn":
			_tip.text = "左邊第一格是你，第二格薯仔，第三格 Jimmy。\n移到想玩的角色，按 A 確定。"
	_tip.visible = tips.has(tk)
	_tip.rect_position = Vector2(size.x * 0.6, 14)
	_tip.autowrap = true
	_tip.rect_size.x = size.x * 0.28
	_rec.visible = File.new().file_exists("user://abao_rec.txt")
	_rec.rect_position = Vector2(size.x / 2 - 160, size.y - 44)
