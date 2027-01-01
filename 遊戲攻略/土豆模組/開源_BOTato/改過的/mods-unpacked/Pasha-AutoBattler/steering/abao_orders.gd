extends Node
# [阿寶新增 12-31] 口令插口：司機先生講的話，在電腦那邊變成一個小檔，這裡讀了就改隊友走位的計分。
# 掛在 Main 底下，每一波都是新的，所以口令到這一波結束就自動清掉。
# 只多加幾分，不碰閃子彈、閃衝撞的分數；只管程式隊友，不管真人。
# 「撐一下」：{"cover":"on"} 幫一號走位，只借走位，不碰他的商店。他要先放開搖桿再推，才算拿回去；這一波打完也會放手。
# 檔案：user://abao_order.json  {"id":"每次不同","pos":"follow|away|none|keep","pick":"gold|none|keep","who":0,"secs":12,"to":0}
# to：叫誰。0 全部的隊友，1 薯仔（第 2 格），2 Jimmy（第 3 格）

const FILE = "user://abao_order.json"
const POLL = 0.05            # 幾秒看一次檔案
const FOLLOW_RADIUS = 180.0  # 跟著：離發話的人這麼近就不拉了
const AWAY_RADIUS = 500.0    # 離遠一點：比這近就往外推
const PULL = 2.5             # 繩子多用力（BOTato 給工程師守砲台的力道）
const GOLD = 2.5             # 撿材料：一顆當幾分（平常 0.8）。12-31 考過：跟不下令差不多，隊友本來就會撿；
                             # 也試過「直直走去最多的那一堆」，反而撿更少，不要再試那個做法
const PICK_SECS = 12.0       # 撿材料多久後恢復

var pos = "none"
var pick = "none"
var pos_of = {}              # 哪一格 → 他自己的走位；沒有就看 pos
var pick_to = 0
var who = 0
var _pick_left = 0.0
var _wait = 0.0
var _last_id = ""
const COVER = "user://abao_cover.txt"   # 寫給外面看：on 接手了｜stick 他拿回去了｜wave 這波打完
var cover = false
var _let_go = false          # 他的手離開過搖桿沒
var _gold_before = {}        # 哪個 world 原本的材料分數
var _fresh = false           # 有新口令，還沒用到走位上

# 這一波真的發生的事：給隊友吐槽用，他只准講這裡有的
const MOMENT = "user://abao_moment.json"
const LOW = 0.25             # 血剩這麼少算「快死了」
var _seen = []               # 每個玩家 {low 最低血量比例, hits 被打幾次, dead 倒在第幾秒, hp 上一次的血, cried 喊過沒}
var _t = 0.0
var _closed = false
var _n = 0


func _ready() -> void:
	_last_id = str(_read().get("id", ""))    # 開波時就在的是舊口令，不算


func _process(delta: float) -> void:
	_watch(delta)
	if pick != "none":
		_pick_left -= delta
		if _pick_left <= 0.0:
			pick = "none"
	_wait -= delta
	if _wait > 0.0:
		return
	_wait = POLL
	var o = _read()
	var id = str(o.get("id", ""))
	if id == "" or id == _last_id:
		return
	_last_id = id
	if str(o.get("cover", "")) == "on" and not cover:
		cover = true
		_let_go = false
		_cover_say("on")
	var a = str(o.get("pos", "keep"))
	var to = int(o.get("to", 0))
	if a in ["follow", "away", "none"]:
		if to > 0:
			pos_of[to] = a
		else:
			pos = a
			pos_of = {}
	var b = str(o.get("pick", "keep"))
	if b in ["gold", "none"]:
		pick = b
		pick_to = to
		_pick_left = clamp(float(o.get("secs", PICK_SECS)), 1.0, 90.0)
	who = int(clamp(float(o.get("who", 0)), 0, 3))
	_fresh = true


# 每一格問一次：這一格要不要由電腦幫他走
func covering(manual: Vector2) -> bool:
	if not cover:
		return false
	if manual.length() < 0.2:
		_let_go = true
	elif _let_go and manual.length() > 0.35:
		cover = false
		_cover_say("stick")
	return cover and _let_go


func _cover_say(what: String) -> void:
	var f = File.new()
	if f.open(COVER, File.WRITE) == OK:
		f.store_string(what)
		f.close()
	print("BOTLOG COVER %s ms=%d" % [what, OS.get_ticks_msec()])


func _read() -> Dictionary:
	var f = File.new()
	if not f.file_exists(FILE) or f.open(FILE, File.READ) != OK:
		return {}
	var t = f.get_as_text()
	f.close()
	var j = JSON.parse(t)
	return j.result if j.error == OK and j.result is Dictionary else {}


# gather() 之前：材料值多少
func before(world, idx = 1) -> void:
	var k = world.get_instance_id()
	if pick == "gold" and (pick_to == 0 or pick_to == idx):
		if not _gold_before.has(k):
			_gold_before[k] = world.gold_value_override
		world.gold_value_override = GOLD
	elif _gold_before.has(k):
		world.gold_value_override = _gold_before[k]
		_gold_before.erase(k)


# gather() 之後、choose() 之前：站哪裡
func after(world, player, main) -> void:
	if _fresh:
		_fresh = false
		print("BOTLOG ORDER id=%s pos=%s pick=%s who=%d ms=%d of=%s" % [_last_id, pos, pick, who, OS.get_ticks_msec(), str(pos_of)])
	var p = world.profile
	var my = str(pos_of.get(player.player_index, pos))
	var boss = main._players[who] if who != player.player_index and who < main._players.size() else null
	if boss != null and (not is_instance_valid(boss) or boss.dead):
		boss = null      # 發話的人倒了，隊友自己打
	if my == "none" or boss == null:
		return
	for k in ["anchor_radius", "anchor_inner", "orbit", "orbit_from"]:
		p.erase(k)
	p["anchor"] = boss.position
	p["anchor_w"] = PULL
	if my == "follow":
		p["anchor_radius"] = FOLLOW_RADIUS
	else:
		p["anchor_inner"] = AWAY_RADIUS


func _watch(delta: float) -> void:
	var main = get_parent()
	if _closed or main == null or not ("_players" in main) or main._players.empty() or not ("_wave_timer" in main):
		return
	if main._wave_timer.is_stopped() or main._wave_timer.time_left <= 0.05:
		if _t > 3.0:
			_closed = true
			if cover:
				cover = false
				_cover_say("wave")
			_moment("wave_end", -1)
		return
	_t += delta
	for i in range(main._players.size()):
		if _seen.size() <= i:
			_seen.append({"low": 1.0, "hits": 0, "dead": -1.0, "hp": -1.0, "cried": false})
		var o = _seen[i]
		var p = main._players[i]
		if o["dead"] >= 0.0:
			continue
		if not is_instance_valid(p) or p.dead:
			o["dead"] = stepify(_t, 0.1)
			o["low"] = 0.0
			_moment("dead", i)
			continue
		var hp = float(p.current_stats.health)
		var k = hp / max(float(p.max_stats.health), 1.0)
		if o["hp"] >= 0.0 and hp < o["hp"]:
			o["hits"] += 1
		o["hp"] = hp
		o["low"] = min(o["low"], k)
		if k <= LOW and not o["cried"]:
			o["cried"] = true
			_moment("low", i)


# 先寫暫存再換名字，外面不會讀到一半
func _moment(what: String, who_: int) -> void:
	_n += 1
	var out = []
	for i in range(_seen.size()):
		var o = _seen[i]
		out.append({"bot": CoopService.is_bot_by_index[i], "low": stepify(o["low"], 0.01), "hits": o["hits"], "dead": o["dead"]})
	var f = File.new()
	if f.open(MOMENT + ".tmp", File.WRITE) != OK:
		return
	f.store_string(JSON.print({"id": "%d-%d-%d" % [RunData.current_wave, _n, OS.get_ticks_msec()], "what": what, "who": who_, "wave": RunData.current_wave, "sec": stepify(_t, 0.1), "players": out}))
	f.close()
	var d = Directory.new()
	if d.file_exists(MOMENT):
		d.remove(MOMENT)
	d.rename(MOMENT + ".tmp", MOMENT)
	print("BOTLOG MOMENT %s who=%d wave=%d %s" % [what, who_, RunData.current_wave, str(out)])
