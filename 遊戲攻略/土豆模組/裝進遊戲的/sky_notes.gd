extends Node
# 土豆兄弟更新後讀不到東西時，先看 說明.md 的「土豆兄弟的紙條」
# 給 AI 隊友看的小紙條：現在第幾波、血量、武器、道具、屬性、商店賣什麼、游標停在哪。只讀，不改遊戲任何東西。
# 寫到 文件/Skydive/土豆現在.txt（沒有那個資料夾就寫在 user://）。內容沒變就不寫。

const STATS = [["stat_max_hp", "最大生命"], ["stat_hp_regeneration", "生命再生"], ["stat_lifesteal", "吸血"], ["stat_percent_damage", "傷害%"], ["stat_melee_damage", "近戰"], ["stat_ranged_damage", "遠程"], ["stat_elemental_damage", "元素"], ["stat_attack_speed", "攻速"], ["stat_crit_chance", "爆擊"], ["stat_engineering", "工程"], ["stat_range", "範圍"], ["stat_armor", "護甲"], ["stat_dodge", "閃避"], ["stat_speed", "速度"], ["stat_luck", "幸運"], ["stat_harvesting", "收穫"]]
var _path = "user://sky_notes.txt"
var _last = ""
var _wait = 0.0
var _tips = {}

func _init(_a = null):
	pass

func _ready():
	pause_mode = Node.PAUSE_MODE_PROCESS
	var docs = OS.get_system_dir(OS.SYSTEM_DIR_DOCUMENTS).replace("\\", "/") + "/Skydive"
	var d = Directory.new()
	if d.dir_exists(docs):
		_path = docs + "/土豆現在.txt"
	var f = File.new()
	if f.open(get_script().resource_path.get_base_dir() + "/chars.json", File.READ) == OK:
		var j = JSON.parse(f.get_as_text())
		f.close()
		if j.error == OK and j.result is Dictionary:
			_tips = j.result

func _process(delta):
	_wait -= delta
	if _wait > 0:
		return
	_wait = 1.0
	var t = _look()
	if t == _last or t == "":
		return
	_last = t
	var f = File.new()
	if f.open(_path, File.WRITE) == OK:
		f.store_string(t)
		f.close()

func _call(o, m, a = []):
	if o == null or not is_instance_valid(o) or not o.has_method(m):
		return null
	return o.callv(m, a)

func _name(x):
	if x == null:
		return "?"
	var n = x.get("name")
	var s = tr(str(n)) if n != null else "?"
	if s.find("{0}") >= 0:
		s = s.replace("{0}", str(x.get("value")) if x.get("value") != null else "")
	var tier = x.get("tier")
	if tier != null and int(tier) >= 0 and x.get("weapon_id") != null:
		s += ["", "Ⅱ", "Ⅲ", "Ⅳ"][int(min(tier, 3))]
	return s

func _clean(s):
	s = str(s)
	# 圖示換成屬性的名字：[img=20x20]res://…/elemental_damage.png[/img] → 元素
	var im = RegEx.new()
	im.compile("\\[img[^\\]]*\\]([^\\[]*)\\[/img\\]")
	for m in im.search_all(s):
		var k = "stat_" + m.get_string(1).get_file().get_basename()
		var nm = ""
		for x in STATS:
			if x[0] == k:
				nm = x[1]
		s = s.replace(m.get_string(0), nm)
	var r = RegEx.new()
	r.compile("\\[/?[^\\]]*\\]")
	var out = []
	for x in r.sub(str(s), "", true).split("\n"):
		if x.strip_edges() != "":
			out.append(x.strip_edges())
	return PoolStringArray(out).join("；")

func _tip(x):
	var k = str(x.get("my_id"))
	if not k.begins_with("character_"):
		return ""
	return _tips.get(k.substr(10).replace("_", ""), "")

func _line(x, i):
	var e = _effects(x, i)
	return _name(x) + ("｜" + e if e != "" else "")

func _control(x):
	# 只有 Control 問得到「焦點在誰身上」
	if x is Control:
		return x
	for y in x.get_children():
		var r = _control(y) if not (y is Node2D) else null
		if r != null:
			return r
	return null

func _focus(scene, i, n):
	# 雙人時每個人有自己的游標；單人就是系統的焦點
	var c = null
	var le = scene.get("_latest_focused_element")
	if le is Array and le.size() > i and le[i] != null and is_instance_valid(le[i]):
		c = le[i]
	if c == null and n > 1 and Utils.has_method("get_player_focused_control"):
		c = Utils.get_player_focused_control(scene, i)
	if c == null:
		var any = _control(scene)
		c = any.get_focus_owner() if i == 0 and any != null else null
	if c == null or not is_instance_valid(c):
		return null
	# 商店的游標停在按鈕上，要往上找到那張卡
	for _k in 8:
		if c == null:
			return null
		for f in ["item", "item_data", "upgrade_data"]:
			var it = c.get(f)
			if it is Object and it.get("name") != null:
				return it
		c = c.get_parent()
	return null

func _effects(x, i):
	var s = _call(x, "get_effects_text", [i])
	var o = _clean(s) if s != null else ""
	if x.get("weapon_id") != null:
		var w = _call(x, "get_weapon_stats_text", [i])
		if w != null and _clean(w) != "":
			o = _clean(w) + ("；" + o if o != "" else "")
	return o

func _walk(n, out, depth = 0):
	if depth > 24 or n == null:
		return
	if n is CanvasItem and not n.visible:
		return
	var sc = n.get_script()
	if sc != null:
		var p = str(sc.resource_path)
		if p.ends_with("/shop_item.gd"):
			out["shop"].append(n)
		elif p.ends_with("/upgrade_ui.gd"):
			out["up"].append(n)
	for c in n.get_children():
		_walk(c, out, depth + 1)

func _count(items):
	var seen = {}
	var order = []
	for x in items:
		var k = _name(x)
		if not seen.has(k):
			seen[k] = 0
			order.append(k)
		seen[k] += 1
	var r = []
	for k in order:
		r.append(k + ("×" + str(seen[k]) if seen[k] > 1 else ""))
	return PoolStringArray(r).join("、")

func _look():
	var scene = get_tree().current_scene
	if scene == null:
		return ""
	var sp = str(scene.filename)
	var L = []
	var n = int(RunData.get_player_count())
	var in_run = sp.ends_with("/main.tscn") or sp.find("shop") >= 0
	if in_run:
		var left = ""
		var wt = scene.get("_wave_timer")
		if sp.ends_with("/main.tscn") and wt != null and is_instance_valid(wt):
			left = "，還剩 " + str(int(ceil(wt.time_left / 5.0)) * 5) + " 秒內"
		L.append(("【打怪中】" if sp.ends_with("/main.tscn") else "【商店】") + "第 " + str(RunData.current_wave) + " 波" + left + "，危險 " + str(RunData.current_difficulty) + (("，三人" if n == 3 else "，四人" if n > 3 else "，雙人") if n > 1 else ""))
		var es = RunData.get("elites_spawn")
		if es != null:
			var w = []
			for e in es:
				if e is Array and e.size() > 0 and int(e[0]) >= int(RunData.current_wave):
					w.append(str(e[0]))
			if w.size() > 0:
				L.append("接下來有菁英或部落的波：" + PoolStringArray(w).join("、"))
		for i in n:
			var ch = RunData.get_player_character(i)
			var hp = ""
			var ps = scene.get("_players")
			if ps != null and ps.size() > i and is_instance_valid(ps[i]) and ps[i].get("current_stats") != null:
				hp = "，血 " + str(ps[i].current_stats.health) + "/" + str(ps[i].max_stats.health)
			L.append("■ 玩家 " + str(i + 1) + "：" + _name(ch) + "，等級 " + str(RunData.get_player_level(i)) + "，材料 " + str(RunData.get_player_gold(i)) + hp)
			if _tip(ch) != "":
				L.append("  小抄：" + _tip(ch))
			L.append("  武器：" + _count(RunData.get_player_weapons(i)))
			var its = []
			for x in RunData.get_player_items(i):
				if x != ch and str(x.get("my_id")).find("character") < 0:
					its.append(x)
			L.append("  道具：" + (_count(its) if its.size() > 0 else "還沒有"))
			var st = []
			for s in STATS:
				var v = _call(Utils, "get_stat", [Keys.generate_hash(s[0]), i])
				if v == null:
					v = _call(RunData, "get_stat", [Keys.generate_hash(s[0]), i])
				if v != null and int(v) != 0:
					st.append(s[1] + " " + str(int(v)))
			L.append("  屬性：" + PoolStringArray(st).join("、"))
	else:
		L.append("【選單】" + sp.get_file().replace(".tscn", ""))
	var found = {"shop": [], "up": []}
	var fighting = false
	if sp.ends_with("/main.tscn"):
		var tm = scene.get("_wave_timer")
		fighting = tm != null and is_instance_valid(tm) and tm.time_left > 0
	if not fighting:
		_walk(scene, found)
	if found["shop"].size() > 0:
		L.append("商店賣：")
		for s in found["shop"]:
			var it = s.get("item_data")
			if it == null or s.get("active") == false:
				continue
			var pi = int(s.get("player_index")) if s.get("player_index") != null else 0
			L.append("  " + ("玩家 " + str(pi + 1) + "｜" if n > 1 else "") + _name(it) + " " + str(s.get("value")) + " 元" + ("（鎖住）" if s.get("locked") else "") + ("｜" + _effects(it, pi) if _effects(it, pi) != "" else ""))
	if found["up"].size() > 0:
		L.append("升級選一個：")
		for u in found["up"]:
			var ud = u.get("upgrade_data")
			if ud != null:
				var who = -1          # 往上找這張卡是誰的
				var up = u
				while up != null and who < 0:
					if typeof(up.get("player_index")) == TYPE_INT:
						who = int(up.get("player_index"))
					up = up.get_parent()
				L.append("  " + ("玩家 " + str(who + 1) + "｜" if n > 1 and who >= 0 else "") + _line(ud, max(who, 0)))
	if not fighting:
		for i in max(1, n):
			var it = _focus(scene, i, n)
			if it != null and it is Object and it.get("name") != null:
				L.append(("玩家 " + str(i + 1) + " " if n > 1 else "") + "游標停在：" + _line(it, i))
				if _tip(it) != "":
					L.append("  小抄：" + _tip(it))
	return PoolStringArray(L).join("\n") + "\n"
