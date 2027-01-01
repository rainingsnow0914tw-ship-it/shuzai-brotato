"""薯仔：聽到 → 口令直接做、道具查資料、其他問腦 → 用 6 號的聲音回一句。
用法：python -X utf8 隊友.py <遊戲存檔資料夾> [--腦] [--錄影]          → 開麥克風；遊戲關了自己收工
      python -X utf8 隊友.py <資料夾> --考 <錄音資料夾>              → 不開麥克風、不出聲，拿錄音當耳朵聽到的
規矩：錄音不存，跟他講的話只留字（隊友的小本本/紀錄/），沒在跟他講的不留。打怪沒叫名字一律不理；商店裡講完 25 秒內，口令和問道具可以不叫。沒叫名字又聽不懂的，當作在跟別人講，不回也不記。沒聽清楚只反問一次。
他的聲音：開場講完「錄緊影」才開始錄，只留跟薯仔講的；說「不要錄」馬上停。遊戲不在最前面就不聽。一天花到上限就只剩口令。
個性 隊友個性.md｜記性 記性.py｜名字 隊友設定.json｜花費 帳.py｜腦 薯仔腦.py"""
import numpy as np
import base64, ctypes, hashlib, json, os, pathlib, queue, random, re, subprocess, sys, threading, time, wave
H = pathlib.Path(__file__).parent; sys.dont_write_bytecode = True; sys.path.insert(0, str(H))
import 口令 as K, 外面, 記性, 帳, 語言, 誰在講話
MACH = json.loads((H / "機器設定.json").read_text(encoding="utf-8-sig")) if (H / "機器設定.json").exists() else {}          # 別台電腦才有這個檔（打包.py）
PY = MACH.get("耳朵python") or sys.executable; OPEN, SHOP_OPEN = 8.0, 25.0
CLIP, HEARD, HEARD2, CDIR = {}, {}, {}, None
def load_voice():
    """現在這種語言的短句和「自己的聲音會被聽成什麼」。沒錄成功的那句不要抽到，抽到會整個倒掉。"""
    global CLIP, HEARD, HEARD2, CDIR
    CDIR = 語言.folder(); rd = lambda f: json.loads((CDIR / f).read_text(encoding="utf-8")) if (CDIR / f).is_file() else {}
    CLIP = {k: v for k, l in rd("清單.json").items() if (v := [x for x in l if (CDIR / x[1]).is_file()])}; HEARD, HEARD2 = rd("聽成什麼.json"), rd("聽成什麼_喇叭.json")
load_voice()
ITEMS = json.loads((H / "道具速查.json").read_text(encoding="utf-8"))
def _zh():
    """Percy 的評語裡角色和道具寫英文名，換成遊戲裡的中文名才聽得懂。"""
    M = {" ".join(w.capitalize() for w in k[10:].split("_")): v for k, v in json.loads((H / "角色名字.json").read_text(encoding="utf-8")).items()}; M.update({x["en"]: x["名"] for x in ITEMS.values() if len(x["en"]) > 3}); M.update({"One Armed": M.get("One Arm", "獨臂"), "One-Armed": M.get("One Arm", "獨臂"), "Well-Rounded": M.get("Well Rounded", "全能"), "Engineering": "工程學", "Luck": "幸運", "Life Steal": "生命竊取"})
    r = re.compile(r"(?<![A-Za-z])(" + "|".join(re.escape(k) for k in sorted(M, key=len, reverse=True)) + r")(?![A-Za-z])")
    for x in ITEMS.values(): x["話"] = re.sub(r"(?<=[\u4e00-\u9fff、，]) (?=[\u4e00-\u9fff])|(?<=[\u4e00-\u9fff]) (?=[\u4e00-\u9fff、，])", "", r.sub(lambda m: M[m[1]], x["話"]))
_zh()
def tips(st: str) -> str:
    """商店題：把一號店裡那幾樣和游標那樣的評語翻出來給腦看（Percy 查的，336 個有 335 個）。"""
    if "【商店】" not in st: return ""
    B = {x["名"]: x for x in ITEMS.values() if x["話"]}; got = []
    for l in re.findall(r"(?m)^\s*(?:玩家 1｜|玩家 1 游標停在：)(.+)$", st):
        n = max((k for k in B if l.startswith(k)), key=len, default="")
        if n and n not in got: got.append(n)
    return "\n老玩家的評語（參考，跟他的打法衝突時看打法）：\n" + "\n".join(f"  {n}：{B[n]['評']}。{B[n]['話']}" for n in got[:5]) if got else ""
ITEMQ = re.compile(r"[有係是]?[什甚][麼么]用|咩用|乜用|[做幹]什[麼么]的|好不好|好唔好|要不要[買买]?|買唔買|买唔买|值不值|值唔值|[是係][什甚][麼么]|[係是]咩|效果|點用|厲害嗎|厉害吗|[買买]不[買买]")
THIS = re.compile(r"[這这呢][個个把枝件樣样]|[這这]是|呢[個个]")
STOPREC = re.compile(r"(不要|別|别|唔好|停止|停|不准|唔准|唔使)再?(錄|录)|(錄影|录影|錄音|录音).{0,2}(停|關|关)"); VOICE_FLAG = H / "錄他聲音中.txt"
def front() -> bool:
    """最前面的視窗是不是土豆兄弟。查不到就當作是，寧可多聽。"""
    try:
        u, k = ctypes.windll.user32, ctypes.windll.kernel32; pid = ctypes.c_ulong(); u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
        k.OpenProcess.restype = ctypes.c_void_p; h = k.OpenProcess(0x1000, False, pid.value); b = ctypes.create_unicode_buffer(520); n = ctypes.c_ulong(520)
        ok = k.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, b, ctypes.byref(n)); k.CloseHandle(ctypes.c_void_p(h)); return not ok or b.value.lower().endswith("brotato.exe")
    except Exception: return True
def running() -> bool:
    """十秒看一次遊戲還在不在。"""
    if time.time() - running.t > 10: running.t = time.time(); running.ok = b"Brotato.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq Brotato.exe"], capture_output=True, creationflags=0x08000000).stdout
    return running.ok
running.t, running.ok = 0.0, True
def roast(m: dict, rnd=random.random) -> str:
    """看遊戲記的紙條決定講哪一種。只講真的發生的；一波最多一件，挑最精彩的；沒什麼就閉嘴。"""
    P = m["players"]; me = next((x for x in P if x["bot"]), None); you = next((x for x in P if not x["bot"]), None)
    if not me or not you: return ""
    if m["what"] == "low": return "我快死" if P[m["who"]]["bot"] else "你快死"
    if m["what"] == "dead": return "尾_全倒" if all(x["dead"] >= 0 for x in P) else "我倒了" if P[m["who"]]["bot"] else "你倒了"
    if you["dead"] >= 0: return "尾_你倒"
    if me["dead"] >= 0: return "尾_我倒"
    if min(you["low"], me["low"]) <= .25: return "尾_你險" if you["low"] <= me["low"] else "尾_我險"
    if max(you["hits"], me["hits"]) >= 6: return "尾_你被打" if you["hits"] >= me["hits"] else "尾_我被打"
    if rnd() > .5: return ""          # 沒受傷是好事，但每波都講會煩
    return "尾_都沒事" if not you["hits"] and not me["hits"] else "尾_你沒事" if not you["hits"] else "尾_我沒事" if not me["hits"] else ""
def item_of(text: str, now: str) -> str:
    """他問的是哪一樣：先對名字（比讀音，長的先），再看「這個」＝他的游標停在哪。回道具名，沒有就空的。"""
    a = K.sounds(text); best = ""
    for x in ITEMS.values():
        b = K.sounds(x["名"])
        if len(b) >= 2 and len(b) > len(K.sounds(best)) and any(a[i:i + len(b)] == b for i in range(len(a) - len(b) + 1)): best = x["名"]
    if best: return best
    m = re.search(r"(?m)^(?:玩家 1 )?游標停在：([^｜\n]+)", now) if THIS.search(text) else None
    return re.sub(r"[ⅡⅢⅣ]$", "", m[1].strip()) if m else ""
def item_say(name: str) -> str:
    """一句話講完：有評語先講評語，再講效果。符號改成唸得出來的。"""
    x = next((v for v in ITEMS.values() if v["名"] == name), None)
    if not x: return ""
    e = re.sub(r"([+-])(\d+(?:\.\d+)?)(%?)\s*(%?)([^；，。]*)", lambda m: f"{m[5].strip()}{'加' if m[1] == '+' else '減'}{m[2]}{'%' if m[3] or m[4] else ''}", x["效果"])
    e = "，".join(e.split("；")[:4])[:70]; c = "灰藍紫紅"[x["級"] - 1]; curse = "，留意會加詛咒" if re.search(r"\+\d+ ?詛咒", x["效果"]) else ""
    return f"{name}，{c}色，{e}{curse}。" + (x["話"].split("。")[0] + "。" if x["話"] else "")
class Mate:
    def __init__(s, folder, ear, quiet=False, brain=None, voice=None):
        s.d, s.ear, s.quiet, s.brain, s.voice = folder, ear, quiet, brain, voice; s.until, s.g, s.mouth, s.ended, s.last, s.heard_at, s.gag, s.asked, s.poor, s.named = 0.0, 0, False, 0.0, "", 0.0, 0.0, 0.0, False, 0.0
        s.used, s.calls, s.hist, s.hush, s.cam, s.turn = {}, [], [], False, None, 0; s.pre = None; s.frag, s.frag_at, s.fid, s.tid, s.busy = [], 0.0, 0, 0, None; s.spk = ""; s.last_who = ""; s.say_at = None; s.jim_talk = 0.0; s.care_n = 0; s.shop_at, s.shop_n = 0.0, ""; s.down = set(); s.talk_at = 0.0; s.soft = False; s.jim, s.jim_at, s.jim_pick, s.jim_was = None, 0.0, "", ""; s.cv, s.cv_at = "", 0.0; s.quick, s.web, s.felt, s.cutin, s.huh = None, None, {}, 0.0, 0.0; s.spoke, s.sub, s.hint = 0.0, int(time.time()), 0; s.mid = (s.moment() or {}).get("id"); s.lk = threading.RLock()
        s.book = 記性.本子(folder / "小本本" if quiet else H / "隊友的小本本")          # 考試用的不要寫進真的小本本
    # ---- 看遊戲 ----
    def moment(s):
        try: return json.loads((s.d / "abao_moment.json").read_text(encoding="utf-8"))
        except (OSError, ValueError): return None
    def now(s) -> str:
        try: t = (s.d / "sky_notes.txt").read_text(encoding="utf-8")
        except (OSError, ValueError): return ""
        if "character_selection" in t[:60]:          # 他自己選好了沒有（遊戲那邊真的選到才算）
            try: c = (s.d / "abao_char_done.txt").read_text(encoding="utf-8").strip()
            except (OSError, ValueError): c = ""
            t += f"\n你（薯仔，玩家 2）：" + (f"剛剛想選 {NAMES.get(c[7:], c)}，可是還沒解鎖，選不到，要選別的" if c.startswith("LOCKED:") else f"已經選好 {NAMES.get(c, c)}" if c else "還沒選角色")
        return t
    # ---- Jimmy（只有三人版才有）。誰可以開口由這裡決定，不讓模型自己決定，不然會無限接龍 ----
    def jim_line(s, k):
        t = s.jim.line(k); s.jim_at = time.time(); return s.play(t, s.jim.wav(t).name, "Jimmy", s.jim.CD) if t else ""
    def jim_ask(s, q, st, turn, extra="", keep=None):
        """讓她想一句。中間他又講了別的，就不講了。"""
        t = time.time()
        if "character_selection" in st[:60] and s.jim_pick: st += f"\n你（Jimmy，玩家 3）已經選好 {NAMES.get(s.jim_pick, s.jim_pick)}，講得出為什麼選它。"
        try: a = o["say"] if not extra and (o := s.ready(q, True)) else s.jim.think(q, st, s.hist, extra) if 帳.ok() else ""
        except Exception as x: s.note(Jimmy沒回=type(x).__name__); a = ""; extra or s.jim_line("壞了")
        if keep: keep(bool(a))
        if not a or turn != s.turn: s.show("") if not extra else None; return
        for _ in range(200):          # 等前一個講完（薯仔的戰術題可以講十幾秒，等不夠會把他切斷）
            if not s.mouth: break
            time.sleep(.1)
        if turn != s.turn or s.hush: return
        s.hist.append((q, "Jimmy：" + a) if not extra else ("（沒講話）", "Jimmy：" + a)); s.note(聽=q if not extra else "", 懂="Jimmy", 說=a, 毫秒=round((time.time() - t) * 1000)); s.jim_at = s.spoke = time.time(); at = st[1:st.find("】")] if st[:1] == "【" else None
        if at and s.kind() != at: s.show(""); return          # 想的時候已經換場景
        s.stream(a, s.jim.voice, "Jimmy", at=at)
        if not extra and "薯" in a and s.quick and random.random() < .5: s.talk_back(a, turn)          # 被點名才准回嘴，只准一句，回完就停
    def talk_back(s, a, turn):
        try: k = s.quick("（隊友 Jimmy 大姐對你說）" + a, s.now(), s.hist)
        except Exception: return
        for _ in range(100):
            if not s.mouth: break
            time.sleep(.1)
        if k.get("say") and turn == s.turn and not s.hush: s.hist.append(("（沒講話）", "薯仔：" + k["say"])); s.note(懂="回Jimmy嘴", 說=k["say"]); s.spoke = time.time(); s.stream(k["say"])
    def butt_in(s, q, a, st, turn):
        """薯仔答完，Jimmy 要不要補一句：打怪時不補；隔 20 秒以上；大約三次一次，講到她就一定。"""
        if not s.jim or s.hush or "【打怪中】" in st or turn != s.turn: return
        if "jimmy" in (q + a).lower() or time.time() - s.jim_at > 10 and random.random() < .5:
            s.jim_ask(q, st, turn, f"他說：{q}\n薯仔剛剛回答：{a}\n你可以補一句虧薯仔，或講不同的意見，20 個字以內。沒什麼好講就回空字串。")
    def with_jim(s, text, r) -> bool:
        """剛剛是在跟 Jimmy 講話嗎：叫過她以後，沒叫名字的下一句還是她的。叫薯仔、講你們、停超過 12 秒就不算。"""
        return bool(s.jim and s.jim_talk and time.time() - max(s.jim_talk, s.ended if s.last_who == "Jimmy" else 0) < 12 and not r["叫名字"] and text != UNCLEAR and not re.search(r"你[們们]|大家|[兩两]個|两个|薯仔", text) and not feel(r.get("話") or text) and not JUNK.search(text) and len(K.sounds(text)) >= 2)
    def jim_heard(s, q, t0, text):
        """叫了 Jimmy：口令直接做，其他她自己想。"""
        s.jim_talk = time.time(); s.turn += 1; s.heard_at = time.time(); s.hush = False; r = K.understand("薯仔，" + q) if q else {"問腦": False, "口令": [], "送": {}}
        if not q: return "叫Jimmy", "", s.jim_line("叫我")
        if len(q) <= 9 and re.search(r"在(?:嗎|吗|不在|哪|啊|呀|$)|出[來来]|有沒有在|是不是真|真的(?:是|嗎|吗|啊|假)", q): return "叫Jimmy", "", s.jim_line("在")          # 01-01 司機先生一直確認她在不在：馬上應，不用想
        if not r["問腦"]:
            K.send({**r["送"], "to": 2}, s.d); k = {"跟著我": "來", "離我遠一點": "走", "去撿材料": "撿"}.get(r["口令"][0], "照舊"); return "Jimmy口令", json.dumps(r["送"]), s.jim_line(k)
        s.show(語言.t("在想")); threading.Thread(target=s.gather, args=(q, s.turn, None, True), daemon=True).start(); return "叫Jimmy", "", ""
    def jim_choose(s):
        """進選角色頁就幫她挑一個強的；沒解鎖換下一個；不跟薯仔撞。"""
        st = s.now()
        if "character_selection" not in st[:60]: s.jim_pick = ""; s.jim_was = ""; return
        rd = lambda f: (s.d / f).read_text(encoding="utf-8").strip() if (s.d / f).exists() else ""
        try: got = rd("abao_char_done3.txt"); his = rd("abao_char_done.txt")
        except (OSError, ValueError): return
        if s.jim_pick and not got.startswith("LOCKED:" + s.jim_pick): return
        L = [c for c in STRONG if c not in s.jim_was and c != his]
        if L: s.jim_pick = random.choice(L); s.jim_was += s.jim_pick + " "; (s.d / "abao_char3.txt").write_text(s.jim_pick, encoding="utf-8")
    def watch(s):
        """遊戲發生了什麼 → 要不要開口。我正在講、或他剛講完三秒內，就不插嘴。"""
        m = s.moment(); st = s.now()
        if "【選單】" in st and re.search("title_screen|end_run", st) and (s.d / "abao_build.json").exists(): s.build("none")          # 這一場打完，分工重新商量
        if not s.poor and 帳.low() and "【商店】" in s.now() and not s.mouth: s.poor = True; return s.say("快花完")          # 先講一聲再變安靜
        if (c := s.covered()) and not s.hush: s.note(事="撐一下", 說=c); return s.live(c)
        if not m or m.get("id") == s.mid: return None
        s.mid = m["id"]; r = None
        s.down = {i for i, x in enumerate(m["players"]) if x["dead"] >= 0} if m["what"] != "wave_end" else set()          # 這一波誰倒在地上
        if m["what"] == "dead" and m["who"] == 0: s.soft = True
        elif m["what"] == "wave_end" and m["players"][0]["dead"] < 0: s.soft = False
        if s.jim and m["what"] in ("low", "dead") and (m["who"] == 2 or m["who"] == 1 and m["what"] == "dead" and random.random() < .5 or m["who"] == 0 and m["what"] == "dead" and not s.cv and random.random() < .4):          # 她自己的事她講；薯仔倒了一半機會換她虧
            if m["who"] != 2: s.book.moment(m)
            k = {(2, "low"): "我險", (2, "dead"): "我倒", (1, "dead"): "薯倒", (0, "dead"): "你倒"}[m["who"], m["what"]]
            if not (s.hush or s.mouth or time.time() - s.heard_at < 3 or time.time() - s.jim_at < 8): r = s.jim_line(k)
            s.note(事=m["what"], 誰=m["who"], 波=m["wave"], Jimmy說=r or ""); return r
        s.book.moment(m); k = roast(m)
        if k == "尾_你被打": k = "哄_波尾"
        if s.soft: k = "哄_倒" if k == "你倒了" else "哄_全倒" if all(x["dead"] >= 0 for x in m["players"]) else "哄_波尾" if m["what"] == "wave_end" else k
        if s.cv and m["what"] == "dead" and m["who"] == 0: s.cv = ""; c = 語言.t("撐倒"); s.note(事="撐一下", 說=c); return None if s.hush else s.live(c)          # 是我弄倒的，不可以笑他
        if m["what"] == "wave_end" and time.time() - max(s.talk_at, s.spoke) < 10: s.note(事=m["what"], 誰=m["who"], 波=m["wave"], 血=[x["low"] for x in m["players"]], 說="", 沒講="他剛講過話"); return None
        if not (s.hush or s.mouth or time.time() - s.heard_at < 3):
            t = s.book.recall(m, k); r = s.live(t) if t else s.say(k, fresh=True) if k else None          # 記得的事優先講
        s.note(事=m["what"], 誰=m["who"], 波=m["wave"], 血=[x["low"] for x in m["players"]], 說=r or ""); return r
    def note(s, **k):
        """每句一行：聽到什麼、怎麼理解、做了什麼、回什麼、幾毫秒、第幾波。隔天回顧用，也是剪片的時間軸。"""
        w = re.search(r"第 (\d+) 波", s.now()); k = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), "波": int(w[1]) if w else 0, **k}
        if s.cam and s.cam.on: k.update(影片=s.cam.dir.name, 秒=round(time.time() - s.cam.t0, 1))
        d = s.book.d / "紀錄"; d.mkdir(exist_ok=True)
        with open(d / (time.strftime("%Y-%m-%d") + ".jsonl"), "a", encoding="utf-8") as f: f.write(json.dumps(k, ensure_ascii=False) + "\n")
    def no_voice(s):
        """不錄他的聲音了，連這一段已經錄到的他的聲音也刪掉。"""
        VOICE_FLAG.unlink(missing_ok=True); (s.d / "abao_rec.txt").unlink(missing_ok=True)
        if s.cam and s.cam.dir: s.cam.forget()
    # ---- 開口 ----
    def show(s, t, who=""):
        """先把字打在遊戲畫面上，聲音慢一點再跟上。"""
        s.sub += 1
        try: p = s.d / "abao_say.tmp"; p.write_text(f"{s.sub}\n{who + chr(65372) if who else ''}{t}", encoding="utf-8", newline="\n"); p.replace(s.d / "abao_say.txt")
        except OSError: pass          # 字幕寫不進去就算了，聲音照講
    def say(s, k, fresh=False):
        if not CLIP.get(k): return ""          # 這種語言還沒錄這一類
        now = time.time(); L = [x for x in CLIP[k] if now - s.used.get(x[0], 0) > 600] if fresh else [x for x in CLIP[k] if x[0] != s.last] or CLIP[k]
        if not L: return None          # 這種的十分鐘內都講過了，不重複
        return s.play(*random.choices(L, [s.book.weight(x[0]) for x in L])[0])          # 有人笑過的多講，被嫌的少講
    def live(s, t):
        """現場唸（約一秒），唸過的存著。花滿了、唸不出來就只留字。"""
        s.show(t); f = hashlib.md5(t.encode()).hexdigest()[:8] + ".wav"
        if s.quiet and not s.voice: return s.play(t, "")
        if not (CDIR / f).exists():
            if not 帳.ok(): return s.play(t, "")
            f = (s.voice or voice6)(t)
        return s.play(t, f)
    def stream(s, t, src=None, who="", at=None):
        """腦講的長句：邊做邊播，不等整段做完。回第一個聲音等了幾秒。不要一句一句分開做：聲音會像換了人（12-28），12-31 試過也只快 0.2 秒。"""
        s.show(t, who); s.say_at = at; s.last_who = who
        with s.lk:
            s.last = t; s.used[t] = time.time(); s.g += 1; g = s.g
            if not who: s.book.said(t)
        if s.quiet and (who or not src) or not 帳.ok(): return None
        t0 = time.time(); first, n, gain = None, 0, 0.0; s.mouth = True; s.ear({"stop": 1, "g": g})
        try:
            for c in (src or voice6_stream)(t):
                if g != s.g: break          # 講到一半換話題了
                if at and not first and s.kind() != at: s.show(""); break          # 還沒出聲就換場景了
                a = np.frombuffer(c[:len(c) // 2 * 2], "<i2").astype(np.float32); loud = a[np.abs(a) > 200]
                if len(loud) > 2000 and not gain: gain = min(3.0, max(.5, 5400 / float(np.sqrt((loud ** 2).mean()))))          # 跟錄好的短句一樣大聲
                o = {"pcm": base64.b64encode((30000 * np.tanh(a * (gain or 1.0) / 30000)).astype("<i2").tobytes()).decode(), "g": g}; first = first or time.time() - t0; n += len(a); s.ear(o); s.cam and s.cam.out(o)
        except Exception as x: s.note(聲音沒出來=type(x).__name__)
        s.ear({"end": 1, "g": g}); s.ended = time.time() + max(0, n / 24000 - (time.time() - t0 - (first or 0))) + .5
        if not n: s.mouth = False
        if (who or not src) and n: 帳.add("聲音", n / 24000 * 帳.VOICE, 秒=round(n / 24000, 1))
        return first
    def play(s, t, f, who="", folder=None):
        s.show(t, who); s.say_at = None; s.last_who = who
        with s.lk:
            s.last = t; s.used[t] = time.time(); s.g += 1
            if not who: s.book.said(t)
            if s.quiet or not f: return t
            try:
                with wave.open(str((folder or CDIR) / f)) as w: pcm = w.readframes(w.getnframes())
            except (OSError, EOFError, wave.Error): s.note(聲音檔壞了=f); return t          # 沒聲音也有字幕，不能倒
            s.mouth = True; s.ended = time.time() + len(pcm) / 48000 + 1          # 還沒真的出聲就先當作在講，免得第一個字漏擋
            for o in ({"stop": 1, "g": s.g}, {"pcm": base64.b64encode(pcm).decode(), "g": s.g}, {"end": 1, "g": s.g}): s.ear(o); s.cam and s.cam.out(o)
            return t
    # ---- 聽 ----
    def mine(s, text) -> bool:
        """是不是喇叭剛放出來的我自己的聲音。拿「這句錄音會被聽成什麼」來比，因為廣東話會被聽寫成國語。"""
        a = K.sounds(text)
        for t in [s.last] + [t for t, at in s.used.items() if time.time() - at < 15]:
            for b in (K.sounds(t), K.sounds(HEARD.get(t, "")), K.sounds(HEARD2.get(t, ""))):
                if not a or not b: continue
                hit = sum(x.size for x in __import__("difflib").SequenceMatcher(None, a, b, False).get_matching_blocks())
                if hit / len(a) >= .55: return True
        return False
    def heard(s, text, t0, ms=0):
        text, w = 誰在講話.split(text); s.spk = w
        if len(K.sounds(text)) >= 2 and not s.mouth: s.talk_at = time.time()          # 有人剛講過話，不管聽懂沒有
        t = time.perf_counter(); r = s._heard(text, t0)
        if r[0] not in ("沒叫名字", "自己的聲音", "接話") and (r[0] != "聽不清楚" or r[2]): s.note(**({"誰講": w} if w else {}), 聽=text, 懂=r[0], 做=r[1], 說=r[2], 毫秒=round(ms + (time.perf_counter() - t) * 1000))
        return r
    def fallen(s, a) -> str:
        """這一波誰倒了。倒了就是整波不能動、不能復活，要等下一波。"""
        if "【打怪中】" not in a or not s.down: return ""
        n = [x for i, x in ((0, "一號玩家（真人）"), (1, "薯仔"), (2, "Jimmy")) if i in s.down]
        return "｜已經倒地：" + "、".join(n) + "。倒地的這一波不能動、不能復活，只能看，下一波才會自動站起來：不要叫倒地的人快跑、回來、撐住、小心"
    def scene(s) -> str:
        """現況＋現在是誰在講話。寫在第一行後面，快腦只看第一行。"""
        a, _, b = s.now().partition("\n")
        return a + s.fallen(a) + ("｜【哄人】他剛剛倒下了，心情可能不好" if s.soft else "") + "\n" + b
    def nudge(s, text):
        """聽到有人講話但沒叫名字：在畫面上提醒一下，讓他們知道他有在聽。不出聲、一場最多四次，打怪時不打擾。"""
        if s.hint < 4 and not s.mouth and time.time() > s.ended + 8 and len(K.sounds(text)) >= 4 and "【打怪中】" not in s.now(): s.hint += 1; s.show(語言.t("提醒"))
    def _heard(s, text, t0):
        over = s.mouth or t0 < s.ended + .5; r = K.understand(text); now = time.time(); called = r["叫名字"] or (now - s.named < 4 and not over)          # 「薯仔……（停一下）過來」會被切成兩句
        if over and not called:          # 我在講話時有人插話。喇叭的聲音麥克風幾乎收不到，所以不要當成回音丟掉
            if not K.sounds(text) or s.mine(text) or now - s.cutin < 6: return "自己的聲音", "", ""          # 真的是我自己的，或剛剛才被插過一次（免得自己跟自己聊起來）
            s.cutin = now
        elif over and s.mine(text): return "自己的聲音", "", ""
        if r["叫名字"]: s.jim_talk = 0.0          # 改叫薯仔了
        elif s.with_jim(text, r) and not STOPREC.search(text) and not s.jim.call(text)[0] and not s.hush: return s.jim_heard(text.strip(" ,，。!！?？"), t0, text)
        if s.jim and (j := s.jim.call(text))[0] and not STOPREC.search(text) and not (over and s.mine(text)): return s.jim_heard(j[1], t0, text)
        if (lg := 語言.ask(text)) and (called or not over):          # 「講國語」「講廣東話」：馬上換，下次開也記得
            語言.set(lg); load_voice(); s.hist.clear(); return "換語言", lg, s.say("換好了") if "換好了" in CLIP else ""
        if text == UNCLEAR:
            if over or s.hush or now - s.huh < 40 or now - s.spoke < 4 or not s.brain: return "聽不清楚", "", ""
            s.huh = now; return "聽不清楚", "", s.say("聽不懂")
        if (n := K.cover(text)) and s.brain and (called or not s.hush) and not over:          # 「薯仔你撐一下」：本機判斷，不等腦
            return "撐一下", str(n), s.cover(n)

        free = not called and s.brain and 帳.ok() and not s.hush and not STOPREC.search(text)
        if (called or free) and r["問腦"] and not STOPREC.search(text) and (k := feel(r.get("話") or text) or s.book.habit(r.get("話") or text)) and k in CLIP and ("【打怪中】" in s.now() or len(K.sounds(text)) <= 7):          # 情緒要接得快：直接播錄好的，不經過腦。商店裡長一點的話交給快腦，接得比較貼
            if s.soft and k in ("情_慘", "情_算了", "情_好多怪", "情_好險", "情_虧我") and "哄_慘" in CLIP: k = "哄_慘"
            if k == "情_笑": s.book.react(text)
            if now - s.felt.get(k, 0) < (30 if k == "情_笑" else 5): return "情緒", "", ""          # 一直哈哈哈，不用每次都回
            if s.jim and k in s.jim.LINES and not called and now - s.jim_at > 6 and random.random() < .5: s.felt[k] = now; t = s.jim_line(k); s.hist.append((text, "Jimmy：" + t)); return "情緒", k, t          # 沒叫誰的感嘆，偶爾換她接，一樣只有一個人回
            s.felt[k] = now; t = s.say(k); s.hist.append((text, t)); s.hush = s.hush and not called; return "情緒", k, t
        if free and r["問腦"]:
            if len(K.sounds(text)) < 3 or JUNK.search(text): return "沒叫名字", "", ""
            if "【打怪中】" not in s.now() and QUICK.search(text): s.say("想一下")
            else: s.show(語言.t("在想"))
            threading.Thread(target=s.gather, args=(r.get("話", text), s.turn, (t0, text)), daemon=True).start(); return "接話", "", ""
        if free: called = True
        mood = s.book.react(text)
        st = s.scene(); shop = "【打怪中】" not in st; q = r.get("話", "").strip(" ,，。!！?？")
        if STOPREC.search(text) and (called or t0 < s.until): s.no_voice(); return "不要錄", "", s.say("不錄了")
        if not called and (not shop or t0 > s.until): s.nudge(text); return "沒叫名字", "", ""          # 打怪時沒叫名字一律不理
        if not called and r["問腦"] and mood != "吵" and not (ITEMQ.search(q) and item_of(q, st)): return "沒叫名字", "", ""          # 商店裡在跟別人聊天，略過
        s.heard_at = now; s.until = now + (SHOP_OPEN if shop else OPEN); s.turn += 1
        if called: s.hush = False
        if mood == "吵": s.hush = True; return "收聲", "", s.say("收聲") or ""          # 之後只回口令，叫名字才再開口鬧
        if not r["問腦"]:
            [s.book.order(x) for x in r["口令"]]; K.send({**r["送"], "to": 1} if s.jim and r["叫名字"] else r["送"], s.d);          # 叫薯仔就只有薯仔動；沒叫名字，兩個都動
            s.calls = [x for x in s.calls if now - x[0] < 40] + [(now, r["口令"][0])]
            uncle = called and re.search("叔", text) and now - s.gag > 1200
            if uncle: s.gag = now
            return "+".join(r["口令"]), json.dumps(r["送"]), s.say("阿叔" if uncle else "叫太多次" if sum(x[1] == r["口令"][0] for x in s.calls) >= 3 else r["口令"][0])
        if not q:          # 只叫了名字：等一下看有沒有下一句，沒有才應聲
            s.named = now; n = s.turn
            def later():
                time.sleep(.01 if s.quiet else 1.0)
                if n == s.turn and not s.mouth: s.say("喺度")
            threading.Thread(target=later, daemon=True).start(); return "叫名字", "", ""
        if ITEMQ.search(q) and (n := item_of(q, st)) and (a := item_say(n)): threading.Thread(target=s.live, args=(a,), daemon=True).start(); return "道具：" + n, "", a          # 查資料，不花腦的錢
        if s.brain and 帳.ok(): threading.Thread(target=s.gather, args=(q, s.turn), daemon=True).start(); return "問腦", "", "" if s.pre else s.say("想一下")
        s.book.puzzled(text); again = now - s.asked < 20; s.asked = now          # 同一件事最多反問一次
        return "聽不懂", "", s.say("唔知" if ITEMQ.search(q) else "收唔到" if again else "聽不懂")
    def cover(s, n=40):
        """幫一號走位。手沒回來就一直扶著，n 秒後只是叫他一聲。"""
        if "【打怪中】" not in s.now(): t = 語言.t("店裡撐"); threading.Thread(target=s.live, args=(t,), daemon=True).start(); return t
        try: (s.d / "abao_cover.txt").unlink(missing_ok=True)
        except OSError: pass
        K.send({"cover": "on"}, s.d); s.cv, s.cv_at = "wait", time.time() + n; t = 語言.t(random.choice(("撐", "撐2")))
        threading.Thread(target=s.live, args=(t,), daemon=True).start(); return t
    def covered(s):
        """撐的時候發生的事：他拿回去了、這波打完了、撐太久。回要講的話。"""
        if not s.cv: return ""
        try: x = (s.d / "abao_cover.txt").read_text(encoding="utf-8").strip()
        except OSError: x = ""
        if x == "on" and s.cv == "wait": s.cv = "on"
        if x == "stick": s.cv = ""; return 語言.t(random.choice(("還你", "還你2")))
        if x == "wave": s.cv = ""; return 語言.t("撐完")
        if s.cv == "on" and time.time() > s.cv_at and not s.mouth: s.cv = "late"; return 語言.t("撐久")
        return ""
    def look(s, st, q=""):
        """看一眼遊戲畫面（只有遊戲視窗），選單和商店才看，打怪時求快不看。看不到就算了。"""
        if s.quiet or "【打怪中】" in st: return None
        if not LOOKQ.search(q) and ("【商店】" in st or "游標停在" in st): return None          # 看圖要多等 3～4 秒（12-31 量的）。現況寫得夠清楚就不看，問按鍵、位置才看
        try:
            r = subprocess.run([FFMPEG, "-loglevel", "error", "-filter_complex", "gfxcapture=window_title='^Brotato':capture_cursor=0,hwdownload,format=bgra,scale=960:-2,format=yuvj420p", "-frames:v", "1", "-f", "mjpeg", "-q:v", "5", "-"], capture_output=True, timeout=2.5, creationflags=0x08000000)
            return r.stdout if len(r.stdout) > 5000 else None
        except (OSError, subprocess.SubprocessError): return None
    def cut(s):
        """在商店講的話，一開打就收聲。"""
        if s.say_at == "商店" and s.mouth and s.kind() == "打怪中":
            with s.lk: s.g += 1; s.ear({"stop": 1, "g": s.g}); s.ear({"end": 1, "g": s.g})
            s.say_at = None; s.show(""); s.note(懂="開打了，商店的話收掉")
    def shop_care(s):
        """他一進商店，主動看看他的狀況和店裡四樣，挑一個跟他講。每次進店一次；他正在講話、我剛講過就先等，等太久就算了。"""
        st = s.now()
        if not st.startswith("【商店】"): s.shop_at, s.shop_n = 0.0, ""; return
        now = time.time(); s.shop_at = s.shop_at or now
        if s.shop_n or not s.brain or s.hush or not 帳.ok() or now - s.shop_at < 2.5: return
        if now - s.shop_at > 14: s.shop_n = "錯過"; return
        if s.mouth or s.busy or now - max(s.talk_at, s.spoke, s.ended) < 2.5 or "玩家 1 的店" not in st and "玩家 1｜" not in st: return
        s.shop_n = "講了"; s.tid += 1; s.care_n += 1
        if s.jim and s.care_n % 2: threading.Thread(target=s._jim_care, args=(s.tid, s.turn), daemon=True).start(); return          # 一間店 Jimmy、一間店薯仔
        threading.Thread(target=s._care, args=(s.tid, s.turn), daemon=True).start()
    def _jim_care(s, tid, turn):
        """：輪到她看店。"""
        st = s.scene(); s.jim_ask("", st + tips(st), turn, "（司機先生剛進商店，沒有講話。輪到你關心他：看他的血、屬性、武器、材料和他店裡那四樣、老玩家的評語，挑一個最適合他、買得起的，講一個理由；都不適合就叫他重骰或存錢。先叫司機，40 個字以內，用你的口氣，最後可以順口虧薯仔。）")
    def _care(s, tid, turn):
        t = time.time(); st = s.scene()
        ask = "（他剛進商店，沒有講話。你主動關心他：先看他的血、屬性、武器、材料，再看他店裡那四樣和老玩家的評語，挑一個最適合他、買得起的，講一個理由。都不適合就建議重骰或存錢。他的東西他自己按。40 個字以內，先講重點，不要每次都用一樣的開頭，其他欄位填 keep、web 留空）"
        try: o = s.brain(ask, st + tips(st), s.memo(), s.hist, None)
        except Exception as x: return s.note(懂="商店關心沒回", 做=type(x).__name__)
        if tid != s.tid or turn != s.turn or s.kind() != "商店" or s.mouth or s.talk_at > t or not o["say"]: return s.note(懂="商店關心，沒講", 說=o["say"])          # 他先開口了，聽他的
        s.hist.append(("（剛進商店）", o["say"])); s.note(懂="商店關心", 說=o["say"], 毫秒=round((time.time() - t) * 1000)); s.spoke = time.time(); s.stream(o["say"], at="商店")
    def kind(s) -> str: return (re.match(r"【(.+?)】", s.now()) or [0, ""])[1]
    def cloud(s, o, put, exam=False):
        """雲耳：把這幾秒聲音送 Gemini，聽寫和回答一次拿回來，再走跟平常一樣的路（名字、口令、哄人、換場景都照舊）。"""
        import 雲耳; t = time.time(); p, w = 誰在講話.split(o["text"]); p = pathlib.Path(p[4:]); s.spk = w
        try:
            if not 帳.ok(): return
            x = 雲耳.hear(p.read_bytes(), s.scene(), s.memo(), list(s.hist))
        except Exception as e: s.note(雲耳沒回=type(e).__name__); return
        finally: p.unlink(missing_ok=True)
        if not x["heard"]: return s.cam and s.cam.settle(o["t0"], False, "", drop=False)
        s.pre = (time.time(), x["heard"], x, s.kind()); put({**o, "text": x["heard"] + (誰在講話.TAG[w] if w else ""), "ms": o["ms"] + round((time.time() - t) * 1000), "cloud": 1})
    def ready(s, q, jim):
        """雲耳已經想好的回答，還是同一句、同一個場景、講給同一個人的才能用。"""
        p, s.pre = s.pre, None
        if not p or time.time() - p[0] > 3 or q not in p[1] and K.call(p[1])[1].strip(" ，,。？?") != q and len(set(q) & set(p[1])) < len(q) * .7 or s.kind() != p[3]: return None
        return p[2] if (p[2]["to"] == "Jimmy") == jim else None
    def gather(s, q, turn, fol=None, jim=False):
        """他停頓一下，一句話會被切成兩三段。商店裡多等一下，接起來再想；前半句已經在想了就作廢，連後半句一起重想。"""
        now = time.time()
        with s.lk:
            if s.busy and now - s.busy[1] < 6 and s.spoke < s.busy[1]: s.frag = [s.busy[0]]; s.busy = None; s.tid += 1
            elif now - s.frag_at > 2.5: s.frag = []
            s.frag.append(q); s.frag_at = now; s.fid += 1; me = s.fid
        time.sleep(.05 if s.quiet or s.pre else .25 if s.kind() == "打怪中" else .8)
        with s.lk:
            if me != s.fid:
                if s.cam and fol: s.cam.settle(fol[0], True, fol[1])
                return          # 後面還有，交給最後一段
            q = "，".join(s.frag); s.frag = []; s.tid += 1; tid = s.tid; s.busy = (q, time.time())
        try:
            if jim: s.jim_ask(q, s.scene(), turn); s.jim_talk = time.time() if s.jim_talk else 0.0
            else: s._think(q, s.scene(), turn, fol, tid, s.kind())
        except Exception as x: s.note(回話出錯=repr(x)[:200])
        finally:
            with s.lk:
                if tid == s.tid: s.busy = None
    def _think(s, q, st, turn, fol=None, tid=None, at=None):
        old = lambda: tid is not None and tid != s.tid          # 他又接著講了，這份作廢
        t = time.time(); keep = lambda y: s.cam and fol and s.cam.settle(fol[0], y, fol[1])
        try:
            got = s.ready(q, False) if s.pre and s.pre[2]["to"] != "Jimmy" else None
            if s.pre and s.pre[2]["to"] == "Jimmy" and s.jim: return s.jim_ask(q, st, turn, keep=keep)          # 他沒叫名字，可是聽得出是在問 Jimmy
            if not got and s.quick and len(q) <= 24 and not HARD.search(q):          # 隨口講的，快腦先接；它說難的才往下交給聰明腦
                try: k = s.quick(q, st, s.hist)
                except Exception as x: k = {"kind": "hard", "say": ""}; s.note(快腦沒回=type(x).__name__)
                if old(): return
                if k["kind"] == "chat" and at and s.kind() != at: s.note(聽=q, 懂="場景變了，不講了", 說=k["say"]); s.show(""); return
                if k["kind"] == "chat" and k["say"] and fol and s.jim and turn == s.turn and time.time() - s.jim_at > 6 and random.random() < .55: return s.jim_ask(q, st, turn, keep=keep)          # 沒叫名字的閒聊，偶爾換她接
                if k["kind"] == "chat" and k["say"] and turn == s.turn and s.spoke <= t:
                    s.book.learn(q, k.get("feel", "")); keep(True); s.hist.append((q, k["say"])); s.note(聽=q, 懂="快腦", 說=k["say"], 毫秒=round((time.time() - t) * 1000)); s.spoke = time.time(); s.stream(k["say"], at=at); return
                if k["kind"] == "notme" and fol: keep(False); s.show(""); return
            o = {**got, "web": ""} if got else s.brain(q + ("（這句沒叫你名字。坐在這裡的主要是跟你一起玩的人：講遊戲、問畫面、問按鍵、問你意見、接你剛剛的話、跟你打招呼、問天氣新聞，都是跟你講，要回。但是家裡的事是在跟旁邊的人講，不要接，問句也一樣：吃什麼、買菜、快遞、拿東西、誰去接誰、講電話、叫貓，或是聽不出意思的碎字，say 就留空字串，其他欄位 keep）" if fol else ""), st + tips(st), s.memo(), s.hist, s.look(st, q))
            if old(): return
            if at and s.kind() != at:          # 想的時候已經換場景：拿現在的樣子重想一次，不講過時的
                at = s.kind(); s.note(聽=q, 懂="場景變了，重想", 說=o["say"]); o = s.brain(q + "（他是剛剛在別的場景講的，現在場景變了；過時了就只講一句現在有用的，或 say 留空）", s.scene() + tips(s.now()), s.memo(), s.hist, None)
                if old(): return
            if fol: keep(bool(o["say"]))
            if fol and (not o["say"] or s.spoke > t): s.show(""); return          # 他在跟別人聊天，或我剛答過別句了：不出聲、不留字
        except Exception as e:
            if fol: keep(False); s.show(""); return
            s.note(聽=q, 懂="腦沒回", 做=type(e).__name__, 說="", 毫秒=round((time.time() - t) * 1000)); return          # 腦慢了或壞了：動作照原本的，不呆站
        if turn != s.turn: s.note(聽=q, 懂="腦回太慢，已經講到別的了", 做="", 說=o["say"], 毫秒=round((time.time() - t) * 1000)); return
        act = {k: o[k] for k in ("pos", "pick") if o.get(k, "keep") != "keep"}
        if o.get("cover") == "on" and "【打怪中】" in s.now(): act["cover"] = "on"; s.cv, s.cv_at = "wait", time.time() + 40; (s.d / "abao_cover.txt").unlink(missing_ok=True)
        if act: K.send(act, s.d)
        if o.get("char", "keep") != "keep" and "character_selection" in st[:60]:
            act["char"] = o["char"]
            try: (s.d / "abao_char.txt").write_text(o["char"], encoding="utf-8"); threading.Thread(target=s.locked, args=(o["char"],), daemon=True).start()
            except OSError: pass
        if o.get("build", "keep") != "keep": s.build(o["build"]); act["build"] = o["build"]
        for _ in range(30):          # 等「諗下先」那聲講完
            if not s.mouth: break
            time.sleep(.1)
        s.hist.append((q, o["say"])); s.note(聽=q, 懂="腦", 做=json.dumps(act), 說=o["say"], 毫秒=round((time.time() - t) * 1000)); s.spoke = time.time()
        if o.get("web") and s.web: threading.Thread(target=s._search, args=(o["web"], q), daemon=True).start()          # 一邊講「我查一下」一邊查
        s.stream(o["say"], at=at); s.butt_in(q, o["say"], st, turn)
    def _search(s, ask, q):
        """上網查完再講。打怪時不講長的，等這波打完；他又問了別的事就不插隊。"""
        t = time.time()
        try: a = s.web(ask) if 外面.ok() else ""
        except Exception as x: s.note(查不到=type(x).__name__); a = ""
        a = a or 語言.t("查不到"); ms = round((time.time() - t) * 1000)
        while time.time() - t < 120 and (s.mouth or "【打怪中】" in s.now() or time.time() - s.heard_at < 2): time.sleep(.2)
        s.hist.append((q, a)); s.note(聽=q, 懂="上網查", 做=ask, 說=a, 毫秒=ms); s.spoke = time.time(); s.stream(a)
    def locked(s, c):
        """說了要玩哪個，遊戲回報還沒解鎖 → 馬上老實講，不裝沒事。"""
        for _ in range(40):
            time.sleep(.1)
            try: x = (s.d / "abao_char_done.txt").read_text(encoding="utf-8").strip()
            except (OSError, ValueError): continue
            if x == c: return
            if x == "LOCKED:" + c:
                for _ in range(80):          # 等剛剛那句講完
                    if not s.mouth: break
                    time.sleep(.1)
                t = 語言.t("沒解鎖", NAMES.get(c, c)); s.note(懂="沒解鎖", 說=t); return s.live(t)
    def build(s, b):
        """商量好的分工，隊友下次進商店開始照這個買（shopping/abao_build.gd 讀）。回標題或打完一場就清掉。"""
        p = s.d / "abao_build.json"
        try: p.unlink(missing_ok=True) if b == "none" else p.write_text(json.dumps({"build": b}), encoding="utf-8")
        except OSError: s.note(分工沒寫進去=b)
    def opener(s):
        """開場白每次自己想。一定要講到在錄影；沒講到、腦壞了、沒聲音，就用錄好的那幾句。"""
        p = s.book.d / "開場.json"
        try: old = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError): old = []
        q = (f"（現在{time.strftime('%H')}點，遊戲剛打開，他還沒講話。你先開口打招呼，{語言.name()}，30 個字以內。一定要自然帶到：這場會錄螢幕和整場的聲音（包括慘叫），沒開鏡頭。"
             "可以用小本本裡真的有的事，沒有就不要提以前。不要問他累不累、不要叫他睡。不要跟這幾句像：" + "／".join(old[-5:]) + "）")
        try:
            t = s.brain(q, s.now(), s.memo(), [])["say"] if s.brain and 帳.ok() else ""
            if "錄" in t and ("聲" in t or "音" in t) and s.stream(t) is not None:
                p.write_text(json.dumps((old + [t])[-12:], ensure_ascii=False), encoding="utf-8"); s.note(懂="開場", 說=t); return t
        except Exception as x: s.note(懂="開場想不出來", 做=type(x).__name__)
        return s.say("錄影中")
    def memo(s):
        try: return (s.book.d / "小本本.md").read_text(encoding="utf-8")
        except OSError: return "（第一次一起玩）"
STRONG = ["character_ranger", "character_soldier", "character_brawler", "character_knight", "character_crazy", "character_speedy"]
FFMPEG = __import__("shutil").which("ffmpeg") or "ffmpeg"
NAMES = json.loads((H / "角色名字.json").read_text(encoding="utf-8"))
LOOKQ = re.compile(r"按|撳|掣|哪[裡里邊边]|邊度|边度|畫面|画面|看得到|看到|選不到|选不到|買不到|买不到|卡住|不見|不见|不動|不动|怎[麼么](?:走|弄|用|開|开|進|进|回)|這是什|这是什|呢個係咩")
HARD = re.compile(r"[?？嗎吗呢為为怎哪咩乜邊边幾几買买賣卖選选揀拣鎖锁按撳掣錢钱血槍枪刀救幫帮擋挡跟離离撿捡衝冲走跑]|(?<![一有差早快])[點点](?![點点])|什[麼么]|甚麼|多少|要不要|可不可以|武器|道具|角色|升[級级]|重[骰刷]|過[來]|过来|[玩打用][遠远近]|[近遠远][戰战程]|小心|注意|記[得住]|记[得住]|難度|难度|危[險险]\d|配合|下一?波|這[個波]|这[个波]")          # 要動腦或要做事的：直接給聰明腦，不經過快腦
GOOD = r"強|强|厲害|厉害|猛|勁|劲|[讚赞]|屌|很行|超神|超屌|好高|很高|超高|好[棒準准帥帅快]|很[棒準准帥帅快]|有一套|不錯|不错|高手|好打|好大力"
FEEL = [(k, re.compile(x)) for k, x in [          # 照順序，先對到先算；只收很短、很明顯的情緒
    ("情_虧我", r"^(?!.*我).*[你妳](?:.{0,4})(?:廢|废|爛|烂|笨|蠢|遜|逊|很慢|好慢|太慢|很吵|好吵|搞笑|白[癡痴]|智障|豬|猪|弱|菜|吹牛|臭屁)"),
    ("情_得意", r"我.{0,5}(?:" + GOOD + r"|懂|會玩|会玩|沒問題|没问题)|太?(?:簡單|简单|輕鬆|轻松)|小意思|沒在怕|没在怕|難不倒|难不倒|不怕"),
    ("情_誇我", GOOD),
    ("情_好險", r"好險|好险|差一?[點点]|差[點点]|[嚇吓]死|[嚇吓]到|驚險|惊险|捏.?把"),
    ("情_慘", r"啊啊|完了|完蛋|糟|慘|惨|好痛|死定|不行了|[要快]死了|天啊"),
    ("情_好多怪", r"(?:好|這麼|这么|那麼|那么|超|太)多|一大[堆群]|滿滿|满满|好[擠挤]"),
    ("情_催", r"^(?:快[點点一]*[啊呀啦吧嘛]*|[趕赶][快緊紧][啊呀啦]*|搞快[點点]*|動作快|动作快|加油[啊呀啦]*|[衝冲]啊+)+$"),
    ("情_算了", r"^(?:哎[呀喲哟]*|唉[呀喲哟]*|好[啦了吧]+|算了[啦吧]*|隨便[啦吧]*|随便[啦吧]*|真是的?|好[啊喔哦]*)+$"),
    ("情_笑", r"哈哈|笑死|好好笑|呵呵|嘻嘻"),
    ("情_爽", r"爽|正[呀啊喎]|^耶|耶耶|yes|漂亮|[贏赢]了|打[贏赢]|過關|过关|太好了|成功|舒服|nice")]]
UNCLEAR = "【聽不清楚】"          # 土豆耳朵.py 送來的：真的有人講話，可是聽不出字
DAILY = re.compile(r"吃|飯|饭|餐|天[氣气]|睡|電話|电话|[貓猫]|出門|出门|上班|工作|[開开][車车]|老[婆公]|小孩|洗|衣服")          # 生活上的事，不拿情緒短句去接
def feel(t: str) -> str:
    """一聽就是情緒的短句 → 哪一種；其他回空的。"""
    n = len(re.findall(r"[\u4e00-\u9fff]", t))
    if k := next((k for k, x in FEEL if k in ("情_催", "情_算了") and x.search(re.sub(r"[\W_]", "", t))), ""): return k          # 整句只有「快點快點」「哎呀好啦好啦」，先認這兩種
    return "" if n > 14 or HARD.search(t) or JUNK.search(t) or DAILY.search(t) else next((k for k, x in FEEL if x.search(t.lower())), "")
JUNK = re.compile(r"字幕|志[願愿]者|李宗盛|杨茜茜|[謝谢感]{2}(?:觀|观|大家|收)|[訂订][閱阅]|點贊|点赞|明鏡|明镜|Amara|[優优]{2}独播|獨播|YoYo|Exclusive")          # 沒人講話時，聽寫會自己編出來的字
QUICK = re.compile(r"(?=.*(?:哪|怎|要不要|好不好|好唔好|可不可以|能不能|[嗎吗]|邊|咩|點))(?=.*(?:[買买選选按打鎖锁裝装]|武器|道具|角色|升[級级]|[錢钱]|重[骰刷]|這[個波]|这[个波]))")          # 一聽就是在問遊戲：先出聲應一下
def like(t: str) -> float:
    """開頭那兩個音像不像「薯仔」，只給分數。分數很高卻沒理，就是名字被聽錯了，要補讀音。"""
    a = K.sounds(t)[:4]; R = __import__("difflib").SequenceMatcher
    return max((R(None, "".join(a[i:i + 2]), "".join(K.sounds(n))).ratio() for n in ("薯仔", "阿薯") for i in range(max(1, len(a) - 1))), default=0)
def voice6_stream(t: str):
    sys.path.insert(0, str(H / "聲音")); import 試音
    yield from 試音.V.google_stream(t, {**試音.CFG, "聲音": "Puck", "語氣": 試音.TW if 語言.now == "國語" else 試音.HK})
def voice6(t: str) -> str:
    sys.path.insert(0, str(H / "聲音")); import 錄回應
    sec = 錄回應.one(t, 語言.now)[1]
    if isinstance(sec, str): return ""
    帳.add("聲音", sec * 帳.VOICE, 秒=sec); return hashlib.md5(t.encode()).hexdigest()[:8] + ".wav"
def main():
    exam = pathlib.Path(sys.argv[sys.argv.index("--考") + 1]) if "--考" in sys.argv else None; folder = pathlib.Path(sys.argv[1]); brain = None
    threading.Thread(target=外面.weather, daemon=True).start()          # 先抓好，問的時候不用等
    if "--腦" in sys.argv: import 薯仔腦; cli = 薯仔腦.client(); brain = lambda *a: 薯仔腦.think(cli, *a)
    env = {**os.environ, "ABAO_RECFLAG": str(VOICE_FLAG)}; VOICE_FLAG.unlink(missing_ok=True); (folder / "abao_rec.txt").unlink(missing_ok=True); told = False
    p = subprocess.Popen([PY, "-X", "utf8", str(H / "土豆耳朵.py")] + (["--no-mic"] if exam else []) + (["--三人"] if "--三人" in sys.argv else []) + (["--雲"] if (MACH.get("耳朵") or K.CFG.get("耳朵")) == "雲" else []), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(H / "試玩/耳朵.log", "a", encoding="utf-8") if not exam and (H / "試玩").is_dir() else subprocess.DEVNULL, text=True, encoding="utf-8", env=env, creationflags=0x08000000)
    lk = threading.Lock(); q = queue.Queue()
    def ear(o):
        with lk:
            try: p.stdin.write(json.dumps(o) + "\n"); p.stdin.flush()
            except OSError: pass
    threading.Thread(target=lambda: ([q.put(json.loads(l)) for l in p.stdout if l.startswith("{")], q.put({"dead": 1})), daemon=True).start()
    m = Mate(folder, ear, bool(exam), brain); m.quick = (lambda *a: 薯仔腦.fast(cli, *a)) if brain else None; m.web = (lambda a: 外面.search(cli, a)) if brain else None; files = sorted(exam.glob("*.mp3")) if exam else []
    if "--三人" in sys.argv: import Jimmy; m.jim = Jimmy; 薯仔腦.JIM = True
    if "--錄影" in sys.argv and MACH.get("錄影", True): import 土豆錄影; m.cam = 土豆錄影.機(lambda o: m.note(錄影=o)); m.cam.tries = -20          # 遊戲視窗要十幾秒才出來，多試幾次
    ready, cam_at = False, 0.0
    while True:
        try: o = q.get(timeout=(12 if ready else 60) if exam else .15)
        except queue.Empty:
            if exam: break
            try:          # 一件小事出錯，不能讓兩個整晚都沒聲音
                if x := m.watch(): print("看到：" + x, flush=True)
                m.cut(); m.shop_care()
                if m.jim: m.jim_choose()
            except Exception as x: m.note(看遊戲出錯=repr(x)[:200])
            if m.cam:
                if time.time() - cam_at > 4: cam_at = time.time(); m.cam.auto(not m.mouth)
                if m.cam.on and not front(): VOICE_FLAG.unlink(missing_ok=True)          # 切去別的視窗（例如跟他講話），那段聲音連存都不存
                elif told and m.cam.on and not m.mouth and time.time() > m.ended + .5 and not m.cam.mute: VOICE_FLAG.write_text(str(m.cam.dir), encoding="utf-8"); (folder / "abao_rec.txt").write_text("1")          # 開場那句講完才開始錄他
            if not running(): break          # 遊戲關了就收工
            continue
        if "ready" in o:
            ready = True
            if exam: m.until = 9e18; [ear({"wav": str(f)}) for f in files]
            else:
                if m.cam:
                    def hello():
                        nonlocal told
                        if "--接手" in sys.argv: pass          # 玩到一半換新版：不重講錄影，也不寫「薯仔回來了」（他會問你去哪了）
                        else: m.opener()
                        told = True          # 講完才准錄他的聲音
                        for _ in range(150):
                            if not m.mouth: break
                            time.sleep(.1)
                        if m.jim and "--接手" not in sys.argv: time.sleep(.6); m.jim_line("進場")
                    threading.Thread(target=hello, daemon=True).start()
                if not m.cam:          # 不錄影的電腦：一樣打招呼，Jimmy 一樣出場
                    m.live(m.book.greet())
                    if m.jim: threading.Timer(7, lambda: m.jim_line("進場")).start()
                m.until = time.time() + OPEN
        elif "mouth" in o:
            m.mouth = bool(o["mouth"]); m.cam and m.cam.mouth(m.mouth)
            if not m.mouth: m.ended = time.time()
        elif "text" in o:
            o["say"], _w = 誰在講話.split(o["text"])
            if o["text"].startswith("【聲音】"):
                if exam or front(): threading.Thread(target=m.cloud, args=(o, q.put), daemon=True).start()
                else: pathlib.Path(o["say"][4:]).unlink(missing_ok=True)          # 切去別的視窗：聲音不送出去
                continue
            if not exam and not o.get("cloud") and not front() and not K.call(o["say"])[0]:          # 在別的視窗講話，沒叫他才不理（12-31 玩家一邊跟他講一邊喊他，整句被丟掉）
                print(f"（聽到 {len(o['text'])} 個字，沒理：遊戲不在最前面）", flush=True)
                if m.cam: m.cam.settle(o["t0"], False, o["say"], drop=True)
                continue
            try: r = m.heard(o["text"], o["t0"], o["ms"])
            except Exception as x: m.note(聽話出錯=repr(x)[:200]); continue
            if m.cam and r[0] != "接話": m.cam.settle(o["t0"], r[0] not in ("沒叫名字", "自己的聲音", "不要錄"), o["say"])          # 不是跟薯仔講的，聲音也刪掉
            if exam: m.until = 9e18
            if exam or r[0] not in ("沒叫名字", "自己的聲音"): print(o["text"], "→", *r, f"｜轉字 {o['ms']} 毫秒", flush=True)
            else: print(f"（聽到 {len(o['text'])} 個字，沒理：{r[0]}；像在叫他 {like(o['text']):.2f}{'，開頭的音 ' + ' '.join(K.sounds(o['text'])[:2]) if like(o['text']) >= .6 else ''}）", flush=True)          # 只留字數，不留內容
        elif "dead" in o: break
    m.book.close()          # 收工前把這一場寫進小本本
    VOICE_FLAG.unlink(missing_ok=True); (folder / "abao_rec.txt").unlink(missing_ok=True)
    if m.cam: m.cam.stop(True)
    ear({"quit": 1})
if __name__ == "__main__": main()
