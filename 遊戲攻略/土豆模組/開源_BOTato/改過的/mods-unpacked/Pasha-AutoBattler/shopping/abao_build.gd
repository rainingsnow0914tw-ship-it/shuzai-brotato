extends Reference
# [阿寶新增 12-31] 商量好的分工：一號說「你玩遠的、我玩近的」，隊友之後買武器、選升級就照這個。
# 只改隊友自己的購物計畫。檔案 user://abao_build.json {"build":"ranged|melee|tank|attack|none"}，沒有檔案就照原本的。

const FILE = "user://abao_build.json"
const GUARD = ["stat_max_hp", "stat_armor", "stat_hp_regeneration", "stat_dodge", "stat_lifesteal"]
const HIT = ["stat_percent_damage", "stat_attack_speed", "stat_crit_chance"]


static func current() -> String:
	var f = File.new()
	if not f.file_exists(FILE) or f.open(FILE, File.READ) != OK:
		return "none"
	var j = JSON.parse(f.get_as_text())
	f.close()
	return str(j.result.get("build", "none")) if j.error == OK and j.result is Dictionary else "none"


static func apply(plan, character_id = ""):
	if RunData.get_player_count() > 2 and character_id != "":          # 有兩個以上隊友時，分工只算薯仔（第 2 格）的
		var c = RunData.get_player_character(1)
		if c == null or c.my_id != character_id:
			return plan
	var b = current()
	if not b in ["ranged", "melee", "tank", "attack"]:
		return plan
	var st = plan["stats"].duplicate()
	if b == "ranged" or b == "melee":
		plan["weapon_type"] = b
		plan["weapon_set"] = ""
		plan["prefer_weapons"] = []
		var mine = "stat_ranged_damage" if b == "ranged" else "stat_melee_damage"
		var other = "stat_melee_damage" if b == "ranged" else "stat_ranged_damage"
		st[mine] = max(float(st.get(mine, 0.0)), 8.0)
		st.erase(other)
	elif b == "tank":
		for k in GUARD:
			st[k] = max(float(st.get(k, 0.0)), 4.0) * 2.0
	else:
		for k in HIT:
			st[k] = max(float(st.get(k, 0.0)), 4.0) * 1.6
	plan["stats"] = st
	return plan
