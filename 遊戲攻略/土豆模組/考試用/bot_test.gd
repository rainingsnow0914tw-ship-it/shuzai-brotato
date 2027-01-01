extends Node
# 遙控考官：讀 user://cmd.txt 一行一個指令，做完把結果印到 stderr（@@ 開頭）。只在複本用。
# key F1 [shift]｜down W／up W（按住／放開）｜joy 裝置 鍵號｜axis 裝置 軸 值｜click x y｜shot 名字｜st｜mode 名字｜loc zh_TW｜quit
const WIN = Vector2(1280, 720)          # 左上角、大約螢幕四分之一
var t = 0.0
var hold = {}
var log_t = 0.0
var auto = 0          # >0 = 自動一直打到這一波，然後自己關（環境變數 BOT_AUTO）
var a_t = 0.0
var a_n = 0
var last_scene = ""
var turn = 0
var bought = 0
var mode = "key"      # BOT_MODE：key 鍵盤＋隊友｜pad1 一支手把＋隊友｜pads2 兩支＋隊友｜pads2nobot 兩支、不加隊友
var busy = false
var setup = false
var p1ai = false
func _init(_a = null): pass
func _ready():
	pause_mode = Node.PAUSE_MODE_PROCESS
	setup = OS.get_environment("BOT_SETUP") != ""          # 只幫忙按選單，進到打怪就自己走掉，不動視窗
	if OS.get_environment("BOT_BUILD") != "":
		var bf = File.new()
		if bf.open("user://abao_build.json", File.WRITE) == OK:
			bf.store_string(JSON.print({"build": OS.get_environment("BOT_BUILD")})); bf.close()
	if setup:
		auto = 99
		if OS.get_environment("BOT_MODE") != "": mode = OS.get_environment("BOT_MODE")
		say("SETUP " + mode)
		return
	OS.window_fullscreen = false          # 考試用小視窗，不要蓋住玩家的螢幕
	OS.window_size = WIN; OS.window_position = Vector2(20, 20)
	ProgressData.settings.fullscreen = false
	ProgressData.settings.pause_on_focus_lost = false   # 她點別的視窗時考試照跑
	if OS.get_environment("BOT_MODE") != "": mode = OS.get_environment("BOT_MODE")
	auto = int(OS.get_environment("BOT_AUTO"))
	say("READY " + OS.get_user_data_dir())
func say(s): printerr("@@ ", OS.get_ticks_msec(), " ", s)
func key(code, p, sh = false):
	var e = InputEventKey.new()
	e.scancode = code; e.physical_scancode = code; e.pressed = p; e.shift = sh
	Input.parse_input_event(e)
func tap(code, sh = false):
	key(code, true, sh)
	yield(get_tree().create_timer(0.06), "timeout")
	key(code, false, sh)
func joy(d, b):
	for p in [true, false]:
		var e = InputEventJoypadButton.new()
		e.device = d; e.button_index = b; e.pressed = p; e.pressure = 1.0 if p else 0.0
		Input.parse_input_event(e)
		yield(get_tree().create_timer(0.06), "timeout")
func shot(nm):
	yield(VisualServer, "frame_post_draw")
	var im = get_viewport().get_texture().get_data()
	im.flip_y()
	im.resize(1280, 720)
	im.save_png("user://" + nm + ".png")
	say("SHOT " + nm + " " + str(im.get_size()))
func st():
	var s = get_tree().current_scene
	if s == null: return "no scene"
	var o = str(s.filename).get_file() + " zone=" + str(RunData.current_zone) + " pads=" + str(Input.get_connected_joypads()) + " fps=" + str(Engine.get_frames_per_second()) + " mem=" + str(OS.get_static_memory_usage() / 1048576) + " wave=" + str(RunData.current_wave) + " coop=" + str(RunData.is_coop_run) + " players=" + str(RunData.get_player_count()) + " conn=" + str(CoopService.connected_players)
	if CoopService.get("is_bot_by_index") != null:
		o += " bots=" + str(CoopService.is_bot_by_index) + " cur=" + str(CoopService.current_player_index)
	var ps = s.get("_players")
	if ps != null and s.get("_wave_timer") != null:
		o += " t=" + str(stepify(s._wave_timer.time_left, 0.1))
		for p in ps:
			if is_instance_valid(p): o += " | " + str(p.position.round()) + (" dead" if p.dead else " hp" + str(p.current_stats.health))
	for i in RunData.get_player_count():
		var c = RunData.get_player_character(i)
		o += " | P" + str(i + 1) + " " + (str(c.my_id) if c else "-") + " lv" + str(RunData.get_player_level(i)) + " g" + str(RunData.get_player_gold(i)) + " w" + str(RunData.get_player_weapons(i).size()) + " i" + str(RunData.get_player_items(i).size())
	return o
func _process(d):
	if setup and scene_is("main.tscn"):
		walk(0)
		say("SETUP DONE")
		set_process(false)
		queue_free()
		return
	if not setup and (OS.window_fullscreen or OS.window_maximized or OS.window_size != WIN):          # 遊戲自己會放大，每一格都壓回去
		OS.window_fullscreen = false; OS.window_maximized = false; OS.window_size = WIN; OS.window_position = Vector2(20, 20)
	t += d; log_t += d
	if log_t > 2.0:
		log_t = 0.0
		say("ST " + st())
	if auto > 0: _auto(d)
	if OS.get_environment("BOT_ORDERS") != "": _measure(d)
	if t < 0.1: return
	t = 0.0
	var f = File.new()
	if not f.file_exists("user://cmd.txt"): return
	if f.open("user://cmd.txt", File.READ) != OK: return
	var L = f.get_as_text().split("\n", false)
	f.close()
	Directory.new().remove("user://cmd.txt")
	set_process(false)
	for x in L:
		var w = Array(x.strip_edges().split(" ", false))
		if w.size() == 0: continue
		say("CMD " + x)
		match w[0]:
			"key": yield(tap(OS.find_scancode_from_string(w[1]), w.size() > 2), "completed")
			"down": key(OS.find_scancode_from_string(w[1]), true)
			"up": key(OS.find_scancode_from_string(w[1]), false)
			"joy": yield(joy(int(w[1]), int(w[2])), "completed")
			"jdown", "jup":
				var e = InputEventJoypadButton.new()
				e.device = int(w[1]); e.button_index = int(w[2]); e.pressed = w[0] == "jdown"; e.pressure = 1.0 if e.pressed else 0.0
				Input.parse_input_event(e)
			"axis":
				var e = InputEventJoypadMotion.new()
				e.device = int(w[1]); e.axis = int(w[2]); e.axis_value = float(w[3])
				Input.parse_input_event(e)
			"click": click(float(w[1]), float(w[2]))
			"shot": yield(shot(w[1]), "completed")
			"st": say("ST " + st())
			"loc": TranslationServer.set_locale(w[1])
			"wait": yield(get_tree().create_timer(float(w[1])), "timeout")
			"pads": yield(pads(int(w[1]) if w.size() > 1 else 2), "completed")
			"order":          # order follow gold　＝　pos pick，走跟真的一樣的檔案
				order(w[1], w[2])
			"dump":          # 先進到商店或打怪中（要有玩家資料）才抽得出來
				var dp = load(get_script().resource_path.get_base_dir() + "/dump_items.gd").new()
				dp.run()
				dp.free()
			"focus":
				for c in get_tree().current_scene.get_children():
					if c is Control:
						var o = c.get_focus_owner()
						say("FOCUS " + (str(o.get_path()) if o else "none")); break
			"quit": get_tree().quit()
		yield(get_tree().create_timer(0.12), "timeout")
	say("DONE")
	set_process(true)

# ---- 自動考：第一位玩家用真的按鍵和滑鼠事件，隊友完全不碰 ----
func click(x, y):          # 座標用 640x360 算，視窗多大都會換算
	var k = min(OS.window_size.x / 640.0, OS.window_size.y / 360.0)          # 全螢幕上下可能有黑邊
	x = x * k + (OS.window_size.x - 640.0 * k) / 2; y = y * k + (OS.window_size.y - 360.0 * k) / 2
	var m = InputEventMouseMotion.new()
	m.position = Vector2(x, y); m.global_position = m.position
	Input.parse_input_event(m)
	for p in [true, false]:
		var e = InputEventMouseButton.new()
		e.position = Vector2(x, y); e.global_position = e.position; e.button_index = 1; e.pressed = p
		Input.parse_input_event(e)
func walk(k):
	for c in [KEY_W, KEY_A, KEY_S, KEY_D]: key(c, c == k)
func _auto(d):
	a_t += d
	if a_t < 0.7: return
	a_t = 0.0; a_n += 1
	var s = get_tree().current_scene
	if s == null: return
	var nm = str(s.filename).get_file()
	if nm != last_scene:
		last_scene = nm; a_n = 0; bought = 0; walk(0)
		say("SCENE " + nm + " " + st())
		if nm == "character_selection.tscn":          # 隨機地圖的籤桶：應該是 0、1、2 各一支，加一支「隨機」。重複就是準備動作跑了兩遍
			var zb = s.get("_zone_selection_button"); var ids = []
			for i in zb.get_item_count(): ids.append(zb.get_item_id(i))
			say("ZONES " + str(ids))
		if nm == "difficulty_selection.tscn": say("DANGERS zone=%d 可選 %d 個" % [RunData.current_zone, s._get_unlocked_elements(0).size()])
	if mode != "key":
		_auto_pads(s, nm)
		return
	match nm:
		"title_screen.tscn": tap(KEY_ENTER)
		"character_selection.tscn":
			match a_n:
				1: click(411, 184)
				2: key(KEY_SPACE, true)
				5: key(KEY_SPACE, false)
				6: tap(KEY_F1)
			var pc = s.get("_player_characters")
			if a_n >= 8 and a_n % 2 == 0 and pc != null and pc.size() > 1:
				if pc[1] == null and CoopService.current_player_index == 1: click(93 + 28 * (int(OS.get_environment("BOT_CHAR2")) % 19), 252)
				elif CoopService.current_player_index != 0: click(70, 200)
				elif pc[0] == null: click(93, 252)
		"weapon_selection.tscn":
			match a_n:
				1, 5, 9: click(188, 316)
				3, 7, 11: click(483, 316)
		"difficulty_selection.tscn":
			if a_n % 4 == 1: click(215, 257)
		"main.tscn":
			if OS.get_environment("BOT_P1AI") != "" and not p1ai and s._wave_timer.time_left > 0:          # 長時間考試：一號也交給程式（Shift＋空白），才活得久
				p1ai = true; tap(KEY_SPACE, true)
			if s._wave_timer.time_left > 0 and not p1ai:
				turn = (turn + 1) % 8
				walk([KEY_D, KEY_D, KEY_S, KEY_S, KEY_A, KEY_A, KEY_W, KEY_W][turn])
			else:
				walk(0)
				if a_n % 3 == 0: click(160, 80)
				elif a_n % 3 == 1: tap(KEY_ENTER)
		"coop_shop.tscn":
			if a_n == 5 and int(RunData.current_wave) >= auto:
				say("PASS wave " + str(RunData.current_wave)); auto = 0; yield(shot("end"), "completed"); get_tree().quit()
			elif a_n in [5, 6]: click(160, 68 + 32 * (a_n - 5))
			elif a_n >= 8 and a_n % 3 == 2: click(160, 345)
		_:
			if a_n > 6: say("END " + nm + " " + st()); auto = 0; yield(shot("end"), "completed"); get_tree().quit()

func scene_is(x): return get_tree().current_scene != null and str(get_tree().current_scene.filename).get_file() == x
func pads(k = 2):          # 從標題走到選角色、打開合作、兩支手把都加入；每一步看到了才往下
	for _i in 20:
		if scene_is("character_selection.tscn"): break
		if scene_is("title_screen.tscn"): tap(KEY_ENTER)
		yield(get_tree().create_timer(1.0), "timeout")
	yield(get_tree().create_timer(1.0), "timeout")
	for _i in 6:
		if RunData.is_coop_run: break
		click(411, 184)
		yield(get_tree().create_timer(1.0), "timeout")
	for dev in k:
		for p in [true, false]:
			var e = InputEventJoypadButton.new()
			e.device = dev; e.button_index = 0; e.pressed = p; e.pressure = 1.0 if p else 0.0
			Input.parse_input_event(e)
			yield(get_tree().create_timer(1.6 if p else 0.6), "timeout")
		say("PAD " + str(dev) + " " + st())

# ---- 搖桿考試：BOT_STICK=1。像真的手指那樣推過去、停一下、放開，看游標走幾格（應該剛好 1 格） ----
var stuck_done = false
var _hops = {}
var _hop_last = {}
func _focs() -> Dictionary:          # 三種「現在停在哪」：合作選單的、升級頁自己的、Godot 內建的
	var sc = get_tree().current_scene
	var o = {"co": Utils.get_player_focused_control(sc, 0), "gui": null, "up": null, "bot": Utils.get_player_focused_control(sc, 1)}
	for c in sc.get_children():
		if c is Control: o["gui"] = c.get_focus_owner(); break
	var ui = get_node_or_null("/root/Main/UI/CoopUpgradesUI")
	if ui != null and ui.visible:
		var pc = ui._get_player_container(0)
		if pc != null and pc.get("focus_emulator") != null: o["up"] = pc.focus_emulator.focused_control
	return o
func _hop_watch():
	var n = _focs()
	for k in n:
		if n[k] != _hop_last.get(k): _hops[k] = _hops.get(k, 0) + 1; _hop_last[k] = n[k]
func _ax(axis, v):
	var e = InputEventJoypadMotion.new()
	e.device = 0; e.axis = axis; e.axis_value = v
	Input.parse_input_event(e)
func stick(axis, dir, name_):          # 像真的拇指：推過去、抖著停半秒、有點斜、再放開
	_hop_last = _focs(); _hops = {}
	for v in [0.1, 0.25, 0.4, 0.55, 0.7, 0.85, 0.95]:
		_ax(axis, v * dir); _ax(1 - axis, v * 0.2); yield(get_tree(), "idle_frame"); _hop_watch()
	for _i in 50:
		_ax(axis, rand_range(0.88, 1.0) * dir); _ax(1 - axis, rand_range(-0.35, 0.35)); yield(get_tree(), "idle_frame"); _hop_watch()
	for v in [0.7, 0.55, 0.45, 0.52, 0.4, 0.15, 0.0]:
		_ax(axis, v * dir); _ax(1 - axis, 0.0); yield(get_tree(), "idle_frame"); _hop_watch()
	yield(w8(0.25), "timeout"); _hop_watch()
	var c = _hop_last["up"] if _hop_last["up"] != null else _hop_last["co"]
	printerr("@@ STICK " + name_ + " hops=" + str(_hops) + " at=" + (str(c.name) if c != null and is_instance_valid(c) else "-"))
func w8(x): return get_tree().create_timer(x)
func _auto_pads(s, nm):
	if busy: return
	var np = 1 if mode in ["pad1", "duo"] else 2
	var bot = mode != "pads2nobot"
	match nm:
		"title_screen.tscn":
			busy = true
			if Input.get_connected_joypads().size() == 0:          # 真手把關機時，假裝插一支
				Input.joy_connection_changed(0, true, "Xbox Wireless Controller", ""); say("FAKE PAD " + str(Input.get_connected_joypads()))
			if mode == "duo":          # 不按住 A，看會不會自己加入；第二支手把硬要進來也擋得住
				tap(KEY_ENTER); yield(w8(5.0), "timeout"); say("DUO auto " + st())
				var cf = File.new()
				if OS.get_environment("BOT_CHAR") != "" and cf.open("user://abao_char.txt", File.WRITE) == OK: cf.store_string(OS.get_environment("BOT_CHAR")); cf.close()
				yield(w8(2.5), "timeout"); say("DUO bot first " + st())
				if OS.get_environment("BOT_STICK") == "fast":          # 只考選角色這一頁，考完就關
					for k in [[0, 1, "char right"], [0, 1, "char right"], [1, 1, "char down"], [0, -1, "char left"], [1, -1, "char up"]]: yield(stick(k[0], k[1], k[2]), "completed")
					for q in [["fast right x6", [1, 1, 1, 1, 1, 1]], ["fast left x4", [-1, -1, -1, -1]], ["R L R L", [1, -1, 1, -1]]]:          # 老手快撥：推 60 毫秒、放 40 毫秒
						_hop_last = _focs(); _hops = {}
						for dd in q[1]:
							for v in [0.6, 1.0, 1.0, 1.0, 0.95, 0.5, 0.1, 0.0, 0.0]:
								_ax(0, v * dd); yield(get_tree(), "idle_frame"); _hop_watch()
						yield(w8(0.2), "timeout"); _hop_watch(); printerr("@@ STICK " + q[0] + " 走了 " + str(_hops.get("co", 0)) + " 格")
					_hop_last = _focs(); _hops = {}          # 推住一秒
					var t0 = OS.get_ticks_msec()
					var tm = []
					while OS.get_ticks_msec() - t0 < 1500:
						_ax(0, rand_range(0.9, 1.0)); yield(get_tree(), "idle_frame")
						var h0 = _hops.get("co", 0); _hop_watch()
						if _hops.get("co", 0) != h0: tm.append(OS.get_ticks_msec() - t0)
					printerr("@@ STICK 時間 " + str(tm) + " push=" + str(InputService.stick_push) + " axis=" + str(Input.get_joy_axis(0, 0)) + " at=" + str(_focs()["co"]))
					_ax(0, 0.0); yield(w8(0.2), "timeout"); printerr("@@ STICK 推住一秒半 走了 " + str(_hops.get("co", 0)) + " 格")
					printerr("@@ STICK end"); get_tree().quit(); return
				yield(pads(2), "completed")
			else: yield(pads(np), "completed")
			if OS.get_environment("BOT_STICK") == "char":          # 原作者的版本也能考：只有一支手把，在選角色頁推幾下就關
				yield(w8(1.0), "timeout")
				for k in [[0, 1, "char right"], [0, 1, "char right"], [1, 1, "char down"], [0, -1, "char left"], [1, -1, "char up"]]: yield(stick(k[0], k[1], k[2]), "completed")
				printerr("@@ STICK end"); get_tree().quit(); return
			if mode == "duo":          # 第二支手把和 F1 都硬要加入，看會不會變三個人；然後只選自己那一格
				yield(tap(KEY_F1), "completed"); yield(w8(2.5), "timeout"); say("DUO joined " + st())
				yield(joy(0, 15), "completed"); yield(w8(0.3), "timeout"); yield(joy(0, 0), "completed"); yield(w8(2.5), "timeout"); say("DUO picked " + st())
				busy = false; return
			if bot: yield(tap(KEY_F1), "completed"); yield(w8(0.8), "timeout")
			for dev in np:
				for _i in dev + 1:
					yield(joy(dev, 15), "completed"); yield(w8(0.3), "timeout")
				yield(joy(dev, 0), "completed"); yield(w8(0.6), "timeout")
			if mode == "pad1":          # 剛剛那次是替隊友選，焦點會自動跳回自己，再選一次
				yield(w8(0.4), "timeout"); say("AFTER BOT PICK " + st())
				yield(joy(0, 15), "completed"); yield(w8(0.3), "timeout"); yield(joy(0, 0), "completed"); yield(w8(1.2), "timeout")
				busy = false; return
			for _i in 8:          # 幫隊友選角色：用滑鼠
				if not bot or not scene_is("character_selection.tscn"): break
				if CoopService.current_player_index != np: click(70 + 124 * np, 200)
				yield(w8(0.4), "timeout")
				if scene_is("character_selection.tscn"): click(178, 252)
				yield(w8(0.9), "timeout")
			busy = false
		"weapon_selection.tscn":
			busy = true
			yield(w8(0.8), "timeout")
			if OS.get_environment("BOT_STICK") != "":
				for k in [[0, 1, "weapon right"], [0, 1, "weapon right"], [0, -1, "weapon left"]]: yield(stick(k[0], k[1], k[2]), "completed")
			for dev in np:
				if s._has_player_selected[dev]: continue
				yield(joy(dev, 15), "completed"); yield(w8(0.3), "timeout")
				yield(joy(dev, 0), "completed"); yield(w8(0.5), "timeout")
			yield(w8(0.8), "timeout")
			busy = false
		"difficulty_selection.tscn":
			if OS.get_environment("BOT_DANGER") != "":          # 往右推到指定的危險等級再按 A
				if a_n == 2:
					busy = true
					var want = int(OS.get_environment("BOT_DANGER"))          # 看著游標停在幾，按到對為止（數格子會按錯，12-31 說考 5 其實進到 1、4）
					for _i in 14:
						var fc = _focs()["co"]
						var v = int(fc.item.value) if fc != null and fc.get("item") != null and fc.item.get("value") != null else -1
						if v == want: break
						yield(joy(0, 14 if v > want else 15), "completed"); yield(w8(0.25), "timeout")
					yield(joy(0, 0), "completed"); yield(w8(1.0), "timeout"); busy = false
			elif a_n % 3 == 2: joy(0, 0)
		"main.tscn":
			var on = s._wave_timer.time_left > 0
			if OS.get_environment("BOT_P1AI") != "" and not p1ai and on:
				p1ai = true
				tap(KEY_SPACE, true)
				printerr("@@ DANGER " + str(RunData.current_difficulty))
			var ui = get_node_or_null("/root/Main/UI/CoopUpgradesUI")
			if not on and OS.get_environment("BOT_STICK") != "" and ui != null and ui._player_is_choosing.size() > 0 and ui._player_is_choosing[0] and not stuck_done:
				stuck_done = true; busy = true; walk(0)
				yield(w8(1.0), "timeout")
				for k in [[1, 1, "upgrade down"], [1, 1, "upgrade down"], [1, -1, "upgrade up"], [0, 1, "upgrade right"], [0, -1, "upgrade left"]]: yield(stick(k[0], k[1], k[2]), "completed")
				busy = false; return
			if on and OS.get_environment("BOT_COVER") != "" and cover_n < RunData.current_wave:
				cover_n = RunData.current_wave; busy = true; yield(_cover_exam(), "completed"); busy = false; return
			turn = (turn + 1) % 8
			for dev in np:
				var v = [Vector2(1, 0), Vector2(1, 0), Vector2(0, 1), Vector2(0, 1), Vector2(-1, 0), Vector2(-1, 0), Vector2(0, -1), Vector2(0, -1)][(turn + dev * 4) % 8] if on else Vector2.ZERO
				for ax in 2:
					var e = InputEventJoypadMotion.new()
					e.device = dev; e.axis = ax; e.axis_value = v[ax]
					Input.parse_input_event(e)
			if not on and a_n % 2 == 0:
				for dev in np: joy(dev, 0)
		"coop_shop.tscn":
			busy = true
			yield(w8(3.5), "timeout")
			if OS.get_environment("BOT_STICK") != "":
				for k in [[1, 1, "shop down"], [1, 1, "shop down"], [1, -1, "shop up"], [1, -1, "shop up"]]: yield(stick(k[0], k[1], k[2]), "completed")
				var its = s._get_shop_items_container(0)._shop_items
				for n in 6: yield(joy(0, 12), "completed"); yield(w8(0.25), "timeout")          # 回最上面
				yield(joy(0, 13), "completed"); yield(w8(0.25), "timeout")
				for b in [2, 3, 2, 2]:          # 每顆按一下，看鎖住幾個
					yield(joy(0, b), "completed"); yield(w8(0.4), "timeout")
					var c1 = 0
					for it in its: if it.locked: c1 += 1
					printerr("@@ LOCK 按鈕" + str(b) + " 鎖住=" + str(c1) + " 停在=" + str(_focs()["co"].get_path()).right(20) + " focused=" + str(s._focused_shop_item[0]))
				for ac in InputMap.get_actions():
					if str(ac).begins_with("ui_select"): printerr("@@ MAP " + str(ac) + " " + str(InputMap.get_action_list(ac).size()) + " " + (InputMap.get_action_list(ac)[0].as_text() if InputMap.get_action_list(ac).size() > 0 else ""))
				if OS.get_environment("ABAO_TRACE") != "": get_tree().quit(); return
			if OS.get_environment("BOT_B") == "all" and int(RunData.current_wave) == 1:          # 哪顆鍵會把隊友的「預備」取消掉
				for ready in [false, true]:
					for b in [1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 14, 15, 13, 0]:
						if not scene_is("coop_shop.tscn"): break
						var was = s._player_pressed_go_button.duplicate()
						if not was[1]: yield(w8(2.4), "timeout")
						if not scene_is("coop_shop.tscn"): break
						was = s._player_pressed_go_button.duplicate()
						yield(joy(0, b), "completed"); yield(w8(0.15), "timeout")
						if not scene_is("coop_shop.tscn"): break
						if was[1] and not s._player_pressed_go_button[1]: printerr("@@ KEY " + str(b) + " cleared bot GO")
				if scene_is("coop_shop.tscn"):
					s._clear_go_button_pressed(1); yield(w8(0.1), "timeout"); printerr("@@ FORCE clear " + str(s._player_pressed_go_button))
					yield(w8(2.6), "timeout"); printerr("@@ FORCE later " + str(s._player_pressed_go_button))
			for dev in np:
				var g = RunData.get_player_gold(dev)
				yield(joy(dev, 0), "completed"); yield(w8(0.5), "timeout")
				say("BUY P" + str(dev + 1) + " " + str(g) + " -> " + str(RunData.get_player_gold(dev)))
			if int(RunData.current_wave) >= auto:
				say("PASS wave " + str(RunData.current_wave) + " " + mode + " " + st()); auto = 0
				yield(shot("end"), "completed"); get_tree().quit(); return
			for _k in 4:
				for dev in np:
					if not scene_is("coop_shop.tscn") or s._player_pressed_go_button[dev]: continue
					for _i in 5: yield(joy(dev, 13), "completed")
					if OS.get_environment("BOT_B") != "" and _k == 0:          # 一號按 B：看隊友的「預備」會不會被連帶取消、會不會自己按回去
						say("B before " + str(s._player_pressed_go_button)); yield(joy(dev, 1), "completed"); yield(w8(0.2), "timeout")
						if scene_is("coop_shop.tscn"): say("B after " + str(s._player_pressed_go_button)); yield(w8(2.6), "timeout"); say("B later " + str(s._player_pressed_go_button))
					yield(joy(dev, 0), "completed"); yield(w8(0.4), "timeout")
				yield(w8(0.8), "timeout")
				if not scene_is("coop_shop.tscn"): break
			busy = false
		_:
			if a_n > 6: say("END " + nm + " " + st()); auto = 0; yield(shot("end"), "completed"); get_tree().quit()

# ---- 口令考試：BOT_ORDERS=none,follow,away,gold　每一波照順序換一個；開波 1 秒後下令，量距離和地上剩多少材料 ----
var m_t = 0.0
var m_wave = -1
var m_sent = 0
var m_dist = []
var m_gold = []
var m_name = ""
var m_seen = {}
var m_got = [0, 0]
func order(pos, pick, secs = 60):
	var f = File.new()
	if f.open("user://abao_order.tmp", File.WRITE) != OK: return
	f.store_string(JSON.print({"id": str(OS.get_ticks_usec()), "pos": pos, "pick": pick, "who": 0, "secs": secs}))
	f.close()
	var dir = Directory.new()
	if dir.file_exists("user://abao_order.json"): dir.remove("user://abao_order.json")
	dir.rename("user://abao_order.tmp", "user://abao_order.json")
	say("ORDER " + pos + " " + pick)
func _measure(d):
	var s = get_tree().current_scene
	if s == null or not scene_is("main.tscn") or s.get("_players") == null or s._players.size() < 2: return
	var left = s._wave_timer.time_left
	if left <= 0:
		if m_dist.size() > 0:
			m_dist.sort()
			var sum = 0.0; var g = 0.0
			for x in m_dist:
				sum += x
			for x in m_gold:
				g += x
			var near = 0
			var far = 0
			for x in m_dist:
				if x <= 250:
					near += 1
				if x >= 450:
					far += 1
			say("MEASURE wave=%d order=%s n=%d avg=%d mid=%d within250=%d%% beyond450=%d%% gold_on_floor=%.1f hp2=%d" % [RunData.current_wave, m_name, m_dist.size(), sum / m_dist.size(), m_dist[m_dist.size() / 2], 100 * near / m_dist.size(), 100 * far / m_dist.size(), g / m_gold.size(), s._players[1].current_stats.health if is_instance_valid(s._players[1]) else -1])
			m_dist = []; m_gold = []; say("PICKED wave=%d order=%s p1=%d bot=%d left=%d" % [RunData.current_wave, m_name, m_got[0], m_got[1], m_seen.size()]); m_seen = {}; m_got = [0, 0]
		return
	if RunData.current_wave != m_wave:
		m_wave = RunData.current_wave; m_t = 0.0; m_sent = 0; m_dist = []; m_gold = []
		var L = OS.get_environment("BOT_ORDERS").split(",")
		m_name = L[(m_wave - 1) % L.size()]
	m_t += d
	if m_t > 1.0 and m_sent == 0:
		m_sent = 1
		if m_name in ["follow", "away"]: order(m_name, "none")
		elif m_name == "gold": order("none", "gold")
		elif m_name == "followgold": order("follow", "gold")
	if m_t > 0.1 and s._players.size() > 1:          # 每一顆材料是誰撿的：消失的時候離誰近算誰的
		var now = {}
		for g in s._active_golds:
			if is_instance_valid(g):
				now[g.get_instance_id()] = g.global_position
		for k in m_seen:
			if not now.has(k):
				var da = m_seen[k].distance_to(s._players[0].position) if is_instance_valid(s._players[0]) else 99999.0
				var db = m_seen[k].distance_to(s._players[1].position) if is_instance_valid(s._players[1]) else 99999.0
				m_got[1 if db < da else 0] += 1
		m_seen = now
	if m_t < 3.0: return          # 給它兩秒走過去，之後才量
	var a = s._players[0]; var b = s._players[1]
	if not is_instance_valid(a) or not is_instance_valid(b) or a.dead or b.dead: return
	if int(m_t * 10) != int((m_t - d) * 10):
		m_dist.append(a.position.distance_to(b.position))
		var n = 0
		for g in s._active_golds:
			if is_instance_valid(g):
				n += 1
		m_gold.append(n)


# ---- 撐一下：BOT_COVER=1。第 1 波：推著搖桿時下令→放手→再推；第 2 波起：放手到這波打完 ----
var cover_n = 0
func _p1(tag):
	var s = get_tree().current_scene
	if s.get("_players") == null or s._players.size() < 2: return
	var p = s._players[0]
	var f = File.new(); var c = "-"
	if f.open("user://abao_cover.txt", File.READ) == OK: c = f.get_as_text(); f.close()
	say("COVER w%d %s p1=%s hp=%s state=%s left=%.1f" % [RunData.current_wave, tag, str(p.position.round()) if is_instance_valid(p) else "-", ("dead" if p.dead else str(p.current_stats.health)) if is_instance_valid(p) else "-", c, s._wave_timer.time_left])
func _cover_exam():
	Directory.new().remove("user://abao_cover.txt")
	_ax(1, 0.0); _ax(0, 0.0); yield(w8(0.5), "timeout"); _p1("start")
	yield(w8(1.0), "timeout"); _p1("no_order_hands_off")          # 沒下令、沒推：應該站著
	_ax(0, 1.0); yield(w8(0.3), "timeout")
	var f = File.new(); f.open("user://abao_order.json", File.WRITE); f.store_string(JSON.print({"id": str(OS.get_ticks_msec()), "pos": "keep", "pick": "keep", "cover": "on"})); f.close()
	_p1("ordered_still_pushing"); yield(w8(0.8), "timeout"); _p1("pushing_right")          # 手還推著：照他的走
	_ax(0, 0.0)
	for i in 8: yield(w8(0.6), "timeout"); _p1("hands_off")
	if RunData.current_wave == 1:
		_ax(0, -1.0); yield(w8(0.15), "timeout"); _p1("push_left_a"); yield(w8(0.8), "timeout"); _p1("push_left_b")
		_ax(0, 0.0); yield(w8(0.2), "timeout"); _p1("rest_a"); yield(w8(1.0), "timeout"); _p1("rest_b")          # 還給他之後放手：站著
	else:
		while scene_is("main.tscn") and get_tree().current_scene._wave_timer.time_left > 0.1: yield(w8(3.0), "timeout"); _p1("until_end")
		yield(w8(0.5), "timeout"); _p1("after_wave")
