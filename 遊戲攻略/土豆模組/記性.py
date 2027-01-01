"""隊友的小本本。
只存在這台電腦 隊友的小本本/，不上網：
  每一場.jsonl  一場一行：哪天、打到第幾波、誰倒幾次、誰差點死幾次、叫過他什麼
  口頭禪.json  他們常講的情緒短句是哪一種，第二次聽到就直接接，不用想
  笑話.json    每句話講過幾次、講完有人笑（+1）還是被嫌吵（-1）→ 笑過的多講，被嫌的少講
  聽不懂.txt    叫了他但聽不懂的話 → 之後補進 口令講法.txt
  小本本.md    給人和腦看的一頁，每場打完自己重寫；「手寫的」那一段永遠不動
只記跟他講的話，沒叫他的不記。要他忘記，刪掉那個資料夾就好。"""
import json, pathlib, re, time
import 語言
LAUGH = re.compile(r"哈{2,}|呵{2,}|嘻{2,}|笑死|好笑|好好笑|超好笑|笑咗|lol", re.I); HUSH = re.compile(r"收聲|收声|閉嘴|闭嘴|好煩|好烦|好吵|太吵|安靜|安静|靜啲|唔好嘈|不要吵|別吵|别吵")
TIMES = (2, 4, 7, 11)          # 第幾次才拿出來講；每次都講會煩
class 本子:
    def __init__(s, folder):
        s.d = pathlib.Path(folder); s.d.mkdir(parents=True, exist_ok=True); s.all = s._lines("每一場.jsonl"); s.joke = s._json("笑話.json", {}); s.habits = s._json("口頭禪.json", {}); s.told = None; s.new()
    def _lines(s, f):
        r = []
        try:
            for l in (s.d / f).read_text(encoding="utf-8").splitlines():
                try: r.append(json.loads(l))
                except ValueError: pass          # 停電寫一半的那行就不要了
        except OSError: pass
        return r
    def _json(s, f, z):
        try: return json.loads((s.d / f).read_text(encoding="utf-8"))
        except (OSError, ValueError): return z
    def _write(s, f, t):
        p = s.d / (f + ".tmp")
        for i in range(8):          # Windows 偶爾會被掃毒或搜尋佔住一下，等一下再寫；真的寫不進去也不能讓整個薯仔倒掉
            try: p.write_text(t, encoding="utf-8", newline="\n"); p.replace(s.d / f); return
            except OSError: __import__("time").sleep(.03)
    def new(s): s.g = dict(日=time.strftime("%Y-%m-%d %H:%M"), 波=0, 你倒=0, 我倒=0, 你險=0, 我險=0, 叫={}, 全倒=False); s.best = max([x["波"] for x in s.all], default=0)
    # ---- 記 ----
    def moment(s, m):
        """遊戲的紙條。波數變小＝開新的一場，先把上一場收起來。"""
        if m["wave"] < s.g["波"]: s.close()
        P = m["players"]; w = m["who"]; s.g["波"] = max(s.g["波"], m["wave"])
        if m["what"] == "dead": s.g["我倒" if P[w]["bot"] else "你倒"] += 1; s.g["全倒"] = all(x["dead"] >= 0 for x in P)
        if m["what"] == "wave_end":
            for x in P:
                if x["dead"] < 0 and x["low"] <= .25: s.g["我險" if x["bot"] else "你險"] += 1
    def order(s, k): s.g["叫"][k] = s.g["叫"].get(k, 0) + 1
    def puzzled(s, t):
        with open(s.d / "聽不懂.txt", "a", encoding="utf-8") as f: f.write(time.strftime("%m-%d %H:%M ") + t + "\n")
    def said(s, line): j = s.joke.setdefault(line, dict(講=0, 分=0)); j["講"] += 1; s.told = (time.time(), line)
    def react(s, t):
        """講完八秒內有人笑或嫌吵 → 記在那一句上。回 '笑'／'吵'／''。"""
        k = "吵" if HUSH.search(t) else "笑" if LAUGH.search(t) else ""
        if k and s.told and time.time() - s.told[0] < 8: s.joke[s.told[1]]["分"] += 1 if k == "笑" else -1; s.told = None; s._write("笑話.json", json.dumps(s.joke, ensure_ascii=False, indent=1))
        return k
    # ---- 口頭禪：快腦看過一次的情緒短句記下來，第二次起直接脫口而出 ----
    def learn(s, t, f):
        t = re.sub(r"[^\u4e00-\u9fffA-Za-z]", "", t)
        if f and f != "none" and 2 <= len(t) <= 14:
            o = s.habits.setdefault(t, {"種": f, "次": 0}); o["次"] = o["次"] + 1 if o["種"] == f else 1; o["種"] = f; s._write("口頭禪.json", json.dumps(s.habits, ensure_ascii=False, indent=1))
    def habit(s, t):
        """這句（或讀音幾乎一樣的）記過 → 哪種情緒。"""
        t = re.sub(r"[^\u4e00-\u9fffA-Za-z]", "", t)
        if not 2 <= len(t) <= 14: return ""
        import difflib; from 口令 import sounds
        a = sounds(t)
        for k, o in s.habits.items():
            if k == t or difflib.SequenceMatcher(None, a, sounds(k), False).ratio() >= .85: return "情_" + o["種"]
        return ""
    def weight(s, line): return max(.1, 1 + .6 * s.joke.get(line, {}).get("分", 0))
    # ---- 想起來 ----
    def greet(s):
        """見面第一句：真的有打過才講。"""
        if not s.all: return 語言.t("第一次")
        x = s.all[-1]; n = len(s.all)
        try: days = (time.time() - time.mktime(time.strptime(x["日"], "%Y-%m-%d %H:%M"))) / 86400
        except ValueError: days = 0
        if days > 6: return 語言.t("好久", int(days), x["波"])
        if x["你倒"] >= 2: return 語言.t("上次你倒", x["你倒"])
        if x["我倒"] >= 2: return 語言.t("上次我倒", x["我倒"])
        return 語言.t("又見面", x["波"], s.best)
    def recall(s, m, kind):
        """波尾：這種事這一場第幾次了、有沒有破紀錄。沒有特別的就回空的，讓短句去講。"""
        g = s.g
        if m["what"] == "wave_end" and s.all and m["wave"] == s.best + 1 and not g["全倒"]: return 語言.t("破紀錄", m["wave"])
        # 01-01 拿掉「你這場第幾次躺平、又剩一點點血」：是在數他的糗事。我自己的可以數
        if kind == "尾_我險" and g["我險"] in TIMES: return 語言.t("我又險", g["我險"])
        return ""
    def close(s):
        """一場結束：寫一行，重寫小本本。沒打過任何一波就不記。"""
        if s.g["波"] >= 1:
            s.all.append(s.g)
            with open(s.d / "每一場.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps(s.g, ensure_ascii=False) + "\n")
            s._write("笑話.json", json.dumps(s.joke, ensure_ascii=False, indent=1)); s.page()
        s.new()
    def page(s):
        hand = "（可以在這裡寫：他喜歡用什麼角色、習慣叫什麼、講過的約定、不要提的事。程式不會動這一段。）"
        try: hand = (s.d / "小本本.md").read_text(encoding="utf-8").split("## 手寫的\n", 1)[1].split("\n## ", 1)[0].strip() or hand
        except (OSError, IndexError): pass
        A = s.all; t = {}
        for x in A:
            for k, v in x["叫"].items(): t[k] = t.get(k, 0) + v
        fun = [k for k, v in sorted(s.joke.items(), key=lambda z: -z[1]["分"]) if v["分"] > 0][:8]; bad = [k for k, v in s.joke.items() if v["分"] < 0][:8]
        s._write("小本本.md", "\n".join(["# 隊友的小本本", "", "## 手寫的", hand, "", "## 我們打過的", f"一共 {len(A)} 場，最高第 {max(x['波'] for x in A)} 波。你倒過 {sum(x['你倒'] for x in A)} 次，我倒過 {sum(x['我倒'] for x in A)} 次。", *[f"- {x['日']}：第 {x['波']} 波，你倒 {x['你倒']}、我倒 {x['我倒']}、你差點死 {x['你險']}、我差點死 {x['我險']}" + ("，一起倒了" if x["全倒"] else "") for x in A[-10:]], "", "## 他最常叫我做的", "、".join(f"{k} {v} 次" for k, v in sorted(t.items(), key=lambda z: -z[1])) or "還沒有", "", "## 講了有人笑的", *([f"- {x}" for x in fun] or ["還沒有"]), "", "## 講了被嫌的，少講", *([f"- {x}" for x in bad] or ["沒有"]), ""]))
