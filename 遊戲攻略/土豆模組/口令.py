"""土豆的口令：把一句話變成隊友的動作。本機比讀音，不上網、不花錢；拿不準就說「問腦」，不亂做。
用法：python -X utf8 口令.py "薯仔跟著我順便撿材料"            → 印聽成什麼
      python -X utf8 口令.py "薯仔跟著我" --送 <遊戲的存檔資料夾>   → 寫成 abao_order.json 給遊戲（現在只在考試複本用）
講法在 口令講法.txt。遊戲那頭是 開源_BOTato/改過的/…/steering/abao_orders.gd。"""
from __future__ import annotations
import difflib, importlib.util, json, os, pathlib, re, sys, time
HERE = pathlib.Path(__file__).parent
NEED, GAP, LONG = 0.80, 0.08, 10          # 多像才算、要比第二名多像多少、幾個字以上就交給腦
def _pinyin():
    from pypinyin import lazy_pinyin; return lazy_pinyin
PINYIN = _pinyin()
def sounds(t: str) -> tuple:
    """一個字一個音，不分聲調；ㄓㄗ、ㄢㄤ、ㄋㄌ、ㄈㄏ 這種容易聽混的算同一個。"""
    r = []
    for w in re.findall(r"[\u4e00-\u9fff]", t.replace("著", "着")):          # 「著」單獨查會唸成 zhù
        y = PINYIN(w)[0]; y = re.sub(r"^([zcs])h", r"\1", y); y = re.sub(r"^n(?=[aeiouv])", "l", y); r.append(re.sub(r"ng$", "n", y))
    return tuple(r)
CFG = json.loads((HERE / "隊友設定.json").read_text(encoding="utf-8")); NAMES = [CFG["名字"], *CFG["小名"], *CFG["也算叫他"]]
_VAR = {"su": {"su", "xu", "xue", "zu"}, "zi": {"zi", "zai", "cai"}, "zai": {"zi", "zai", "cai"}}          # 「仔」會被聽成 在、再、子、菜
_NS = [[_VAR.get(y, {y}) for y in sounds(n)] for n in NAMES]
def call(t: str) -> tuple:
    """有沒有叫他名字 → (有沒有, 拿掉名字剩下的話)。名字在句首（前面最多一個「喂」）或句尾才算。"""
    ch = [m.start() for m in re.finditer(r"[\u4e00-\u9fff]", t)]; y = [sounds(t[i])[0] for i in ch]
    hit = lambda at, n: at >= 0 and at + len(n) <= len(y) and all(y[at + k] in n[k] for k in range(len(n))) and ch[at + len(n) - 1] - ch[at] < len(n) + 2
    for at in (0, 1):
        for n in _NS:
            if hit(at, n) and (at == 0 or t[ch[0]] in "喂欸誒嘿餵喂背唯嗨哎唉"): return True, re.sub(r"^[\W_]+", "", t[ch[at + len(n) - 1] + 1:])
    for n in _NS:
        for back in (0, 1):
            at = len(y) - len(n) - back
            if at > 0 and hit(at, n) and (not back or t[ch[-1]] in "啊呀喇啦"): return True, re.sub(r"[\W_啊呀]+$", "", t[:ch[at]])
    return False, t
FILL = re.compile(r"[嗯呃啊喔哦噢欸誒唉哎吧啦囉啰喲哟呀嘛哈喇咯㗎]|[\W_]|那個|那个|就是(?!說)|麻煩|麻烦|拜託|拜托|趕快|赶快|趕緊|赶紧|快點|快点|先|^好|^快(?=[去來来跟撿捡過过回])|一下|太|那[麼么]|這[麼么]|这[麼么]|一直|都|再|很|老(?=跟)|全部|就好")
ASK = re.compile(r"乜|咩|點解|点解|[邊边][個个度]|係咪|(.)唔\1|為什[麼么]|为什么|[幹干]嘛|[幹干]什|怎[麼么]|什[麼么]|要不要|是不是|有沒有|有没有|需不需要|該不該|该不该|哪|多少|幾|几個|誰|谁|呢[?？]?$")          # 真的在問 → 腦
PLEASE = re.compile(r"^(?:你|妳)?(?:可不可以|能不能|可以|能)(?:請你|请你)?")                                                                # 「你可以跟著我嗎」是請求，算口令
SAME = [(re.compile("不要|唔好"), "別"), (re.compile("唔使"), "不用"), (re.compile(r"^(.{2,4})\1+$"), r"\1")]          # 不要＝別（「不用」不一樣，是取消）；「撿錢撿錢」只算一次
SELF = re.compile(r"^(?:我|我們|我们|咱們|咱们)(?!們?(?:分開|分开|一起|們一起))(?:自己)?(?:去|來|来|要|想|先|會|会|在|剛|刚|已經|已经|撿|捡|執|执|嚟|跟|過|过|打|玩|買|买|離|离)")          # 在講他自己
OTHER = re.compile(r"佢|他|她|它|牠|霄|司機|司机|剛剛|刚刚|剛才|刚才|昨天|上次|如果|的話|的话|好像|覺得|觉得|以為|以为|本來|本来|還是|还是|說|说|講|讲|了嗎|了吗|怪|死|那[隻只]")   # 在講別人、講過去、假設
NEG = re.compile(r"不|唔|別|别|沒|没|甭")
def clean(t: str) -> str:
    t = FILL.sub("", t)
    for a, b in SAME: t = a.sub(b, t)
    return t
# 第二關：清單對不到時看關鍵的意思。照順序，先對到先算；寫得窄，寧可交給腦。
_ME = r"我(?:[這这]|[這这]?[邊边裡里]|旁|身|後|后|附近)?"
SENSE = [(re.compile(x), n, w) for x, n, w in [
    (r"撿到|捡到|[撿捡]走|[撿捡]不|[撿捡]完|箱|水果|血包|[買买選选升]|[槍枪刀彈弹]|撞|按", "", None),          # 看到這些就不猜
    (r"^(?:你|妳)?[愛爱]怎[麼么].*怎|^(?:你|妳)?[隨随](?:你|妳)?便(?![一亂乱])|[隨随](?:你|妳)(?:的)?(?:便|意|怎|打|$)|(?:照|用)(?:你|妳).{0,4}(?:打|玩|意思|方式)", "隨便打", {"pos": "none", "pick": "none"}),
    (r"^(?:你|妳)?(?:自己|自個)(?:[處处]理|[顧顾看]|打|玩|[來来]|[決决]定|想|搞定|加油)", "隨便打", {"pos": "none", "pick": "none"}),
    (r"(?:不用|別|别)(?:幫我|帮我)?[撿捡收]|[撿捡].{0,2}[夠够]", "不用撿了", {"pick": "none"}),
    (r"不用.{0,2}[跟黏陪]", "不用跟了", {"pos": "none"}),
    (r"(?:別|别)(?:給我|给我)?(?:走|跑|[離离]|[飄飘]|[衝冲]|去).{0,3}(?:[遠远]|[開开]|[丟丢])", "跟著我", {"pos": "follow"}),
    (r"(?:別|别).{0,2}(?:靠|黏|粘|[貼贴]|跟|[擠挤]|待|站|在).{0,2}(?:我|[過过][來来]|一起|旁)", "離我遠一點", {"pos": "away"}),
    (r"^(?:你|妳)?(?:去|[幫帮]忙?|[來来]|[負负][責责]|把|[專专]心).{0,6}(?:[撿捡收吸吃]).{0,4}(?:材料|[錢钱]|地上|[綠绿])|(?:材料|[錢钱]|地上|[綠绿]).{0,5}(?:[撿捡收吸吃])", "去撿材料", {"pick": "gold"}),
    (r"^(?!.*我(?:[這这]|旁|身|後|后))(?:你|妳|我們|我们|[兩两][個个]人?)?(?:走|站|[離离]|往|去|[閃闪]|退|[飛飞]).{0,3}(?:[遠远]|[開开]|旁[邊边]|另[外一]).{0,3}$|^(?:我們|我们|[兩两]個人?|[兩两]个人?|大家)?分(?:[開开頭头散]).{0,2}$", "離我遠一點", {"pos": "away"}),
    (r"^(?:你|妳)?(?:[過过][來来]|[來来]|到|回到?|靠|站|待|跟|陪|往|找|[貼贴]|守).{0,3}" + _ME + r".{0,2}$", "跟著我", {"pos": "follow"}),
    (r"^(?:你|妳)?(?:[過过][來来]|回[來来])(?:陪|找|[幫帮]|跟)我?.{0,2}$", "跟著我", {"pos": "follow"}),
]]
TALK = re.compile(r"[跟給给和](?:著|着)?我.{0,2}(?:[換换]|分|保持|比|要|借|看)|[離离遠远]")          # 「跟我換」「離我…」不是叫他跟
def sense(t: str, neg: bool) -> tuple | None:
    c = clean(t)
    if len(re.findall(r"[\u4e00-\u9fff]", c)) > LONG: return None
    for x, n, w in SENSE:
        if x.search(c):
            if w is None or (n == "跟著我" and not neg and TALK.search(c)): return None
            return n, w, 0.7, "看意思"
    return None
def book() -> list:
    r, cur = [], None
    for l in (HERE / "口令講法.txt").read_text(encoding="utf-8").splitlines():
        l = l.strip()
        if not l or l[0] == "#": continue
        if m := re.match(r"\[(.+?)\]\s*(.*)", l): cur = (m[1], dict(x.split("=") for x in m[2].split())); continue
        c = clean(l); r.append((cur[0], cur[1], l, sounds(c), bool(NEG.search(l))))
    return r
BOOK = book()
def like(a: tuple, b: tuple) -> float:
    if a == b: return 1.0
    m = difflib.SequenceMatcher(None, a, b, False)
    s = m.ratio()
    if s < 0.99 and min(len(a), len(b)) <= 3: s -= 0.12 * (4 - min(len(a), len(b)))          # 短句差一個音就差很多
    if len(a) >= 3 and len(b) >= 3 and len(b) <= len(a) <= len(b) + 3 and any(a[i:i + len(b)] == b for i in range(len(a) - len(b) + 1)): s = max(s, 0.93 - 0.03 * (len(a) - len(b)))          # 整句講法都在裡面，前後多幾個字
    return s
def one(t: str) -> tuple | None:
    """一小句 → (口令名, 內容, 多像, 對到哪個講法)；不是口令回 None。"""
    raw = t.strip(); t = re.sub(r"[嗎吗][?？]?$|好不好$|好嗎$|好吗$|可以嗎$|可以吗$|行不行$", "", raw); ask = t != raw
    t = PLEASE.sub("", t) if ask or re.match(r"^(?:你|妳)?(?:可不可以|能不能)", t) else t
    if OTHER.search(t) or SELF.search(t): return None
    if ASK.search(t): return sense(t, False) if re.match(r"^(?:你|妳)?(?:[愛爱]|[隨随])", t) else None          # 「你愛怎麼打就怎麼打」不是在問
    if ask and not re.match(r"^(?:你|妳)?(?:可不可以|能不能|可以|能)|.*(?:好不好|好嗎|好吗|行不行)$", raw): return None          # 「撿材料嗎？」是在問
    c = clean(t); a = sounds(c); neg = bool(NEG.search(t))
    if not a or len(a) > LONG: return None
    best = {}
    for name, what, line, b, n in BOOK:
        if n != neg: continue          # 有「不要」的只跟有「不要」的比，反過來也是
        for x in ({a, a[1:]} if t[:1] in "你妳" and len(a) > 2 else {a}):
            s = like(x, b)
            if s > best.get(name, (0,))[0]: best[name] = (s, what, line)
    r = sorted(((v[0], k, v[1], v[2]) for k, v in best.items()), reverse=True)
    if not r or r[0][0] < NEED or (len(r) > 1 and r[0][0] - r[1][0] < GAP): return sense(t, neg)
    return r[0][1], r[0][2], round(r[0][0], 2), r[0][3]
_CV = re.compile(r"(?:^| )(?:cen|din|tin) (?:zu |zi |zai )?yi xia|(?:ban|ti) (?:wo|lo) (?:lai )?(?:xian )?(?:cen|din|tin|kon zi|wan|zou|gu)(?: |$)|(?:wo|lo) (?:yao |xian )*(?:qu |lai )?(?:san |yi )?(?:ce suo|xi sou jian|da hao|liao liao|la du zi|jie (?:yi )?(?:ge )?dian hua)")
def cover(t: str) -> int:
    """「你撐一下」「幫我頂一頂」「我要去廁所」→ 幾秒後提醒他（沒講就 40）；不是就 0。「頂住啊」是加油，不算。聽錯也不怕：他手還推著搖桿就不會被搶走。"""
    if re.search(r"剛剛|刚刚|剛才|刚才|昨天|上次|如果|不用|不要|別|别|[他她]", t): return 0
    if not _CV.search(" ".join(sounds(t))): return 0
    m = re.search(r"(\d+|[一二兩两三五十]+)\s*(秒|分)", t); n = 0
    if m: n = int(m[1]) if m[1].isdigit() else {"一": 1, "二": 2, "兩": 2, "两": 2, "三": 3, "五": 5, "十": 10, "二十": 20, "三十": 30}.get(m[1], 0)
    return max(5, min(n * (60 if m[2] == "分" else 1), 600)) if n else 40
def understand(text: str) -> dict:
    """整句：先拿掉名字，再拆成小句。每一小句都聽得懂才算口令；有一句不懂就整句交給腦，不做一半。"""
    called, t = call(text)
    parts = [x for x in re.split(r"[,，。.!！;；、]|然後|然后|順便|顺便|(?<![要用別别])再(?=[去撿捡跟])", t) if FILL.sub("", x)]
    got = [one(x) for x in parts]
    if not got or any(g is None for g in got): return {"叫名字": called, "口令": [], "問腦": True, "話": t}
    o = {}
    for g in got: o.update(g[1])
    return {"叫名字": called, "口令": [g[0] for g in got], "對到": [(g[3], g[2]) for g in got], "送": o, "問腦": False}
def send(o: dict, folder, who: int = 0, secs: float = 12) -> str:
    """寫給遊戲。先寫暫存再換名字，遊戲不會讀到一半。"""
    d = pathlib.Path(folder); i = f"{time.time():.3f}"; t = d / "abao_order.tmp"
    t.write_text(json.dumps({"id": i, "pos": "keep", "pick": "keep", "who": who, "secs": secs, **o}), encoding="utf-8")
    for k in range(20):
        try: os.replace(t, d / "abao_order.json"); return i
        except PermissionError: time.sleep(0.01)          # 遊戲剛好在讀
    raise OSError("寫不進去")
if __name__ == "__main__":
    r = understand(sys.argv[1]); print(json.dumps(r, ensure_ascii=False))
    if "--送" in sys.argv and not r["問腦"]: print("送出", send(r["送"], sys.argv[sys.argv.index("--送") + 1]))
