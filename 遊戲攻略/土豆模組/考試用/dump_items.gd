extends Node
# 抽資料：把遊戲現在真的有的道具和武器，用遊戲自己的文字寫成 user://items.json。遊戲更新後再跑一次（bot_run.sh 用 BOT_DUMP=1）。
func _clean(s):
	var im = RegEx.new()
	im.compile("\\[img[^\\]]*\\][^\\[]*\\[/img\\]")
	var r = RegEx.new()
	r.compile("\\[/?[^\\]]*\\]")
	var out = []
	for x in r.sub(im.sub(str(s), "", true), "", true).split("\n"):
		if x.strip_edges() != "":
			out.append(x.strip_edges())
	return out
func _one(x):
	var o = {"id": str(x.my_id), "名": tr(str(x.name)), "級": int(x.tier), "價": int(x.value), "效果": _clean(x.get_effects_text(0))}
	if x.get("max_nb") != null:
		o["上限"] = int(x.max_nb)
	if x.get("weapon_id") != null:
		o["武器"] = str(x.weapon_id)
		o["數值"] = _clean(x.get_weapon_stats_text(0))
		var ss = []
		for q in x.sets:
			ss.append(tr(str(q.name)))
		o["套裝"] = ss
	return o
func run():
	TranslationServer.set_locale("zh_TW")
	var out = {"道具": [], "武器": []}
	for x in ItemService.items:
		out["道具"].append(_one(x))
	for x in ItemService.weapons:
		out["武器"].append(_one(x))
	var f = File.new()
	f.open("user://items.json", File.WRITE)
	f.store_string(JSON.print(out))
	f.close()
	printerr("@@ DUMP ", out["道具"].size(), " ", out["武器"].size())
