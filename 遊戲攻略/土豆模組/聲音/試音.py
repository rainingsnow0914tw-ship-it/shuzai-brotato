"""土豆隊友的男聲試聽。走 Google 的唸字程式，四個人加起來約 0.02 美元。"""
import concurrent.futures as F, json, pathlib, sys, time, wave
import numpy as np
H = pathlib.Path(__file__).parent; A = H.parents[2]; sys.dont_write_bytecode = True
sys.path[:0] = [str(A / "星露谷夥伴"), str(A / "星露谷夥伴/配音")]
import 唸字 as V; from 錄音 import trim, CFG

NO = "絕對不要大陸口音、不要北京腔、不要兒化音、不要捲舌、不要播音員的字正腔圓。語速偏快、口語。只說台詞本身，說一次。"

TW = "請演一位台北長大的大學男生，用現在台灣年輕人平常講話的國語說這句台詞，輕鬆自然，像跟好朋友打電動。不要大陸腔、不要北京腔、不要兒化音，ㄓㄔㄕㄖ 只要輕輕帶過，不要捲舌太重。也不要台語腔、不要鄉土腔。每個字都要清楚、不要吞字。只說台詞本身，說一次。"          # 口音三選一的一號，01-01 先用這個，等玩家選
TT = "請演一位南部長大的台灣大哥，用很重的台語腔國語（台灣國語）說這句台詞，土土的、熱情、好笑，像坐在旁邊一起打電動的老朋友。" + NO
HM = "請演一位香港男人，用很重的香港腔國語說這句台詞：聲調歪歪的、咬字帶廣東話的味道，自己覺得講得很標準，很好笑，像坐在旁邊一起打電動的老友。" + NO
HK = "請演一位喺香港土生土長嘅男仔，用地道香港口音嘅廣東話講呢句對白，間中夾少少英文，好似坐喺隔籬一齊打機嘅老友。一定要係香港口音，唔好廣州口音，唔好講普通話。語速偏快、口語。淨係講對白，講一次。"
LT = ["來了來了，我跟著你啦！", "欸小心後面，我先清這一群。", "藍色的是第二級喔。你手上都是槍，買那把衝鋒槍，兩把一樣的可以合起來。", "吼，差一點點！沒關係啦，下一波再來。"]
L4 = ["來啊來啊，我跟著你啦！", "欸欸欸，後面後面！我先來清這一群。", "藍色的是第二級捏。你手上都是槍，買那把衝鋒槍就對了啦，兩把一樣的可以合起來。", "吼唷，差一點點而已！沒要緊啦，下一波再來。"]
LH = ["嚟喇嚟喇，我跟住你！", "喂小心後面，我清咗呢堆先。", "藍色嗰個係 level two。你手上全部都係槍，買嗰枝 SMG 啦，兩枝一樣嘅可以合埋一齊。", "嘩，差少少咋！唔緊要，next round 再嚟過。"]
WHO = {"1_台灣沉穩": ("Charon", TW, LT), "2_台灣活潑": ("Puck", TW, LT), "3_台灣_微軟": ("zh-TW-YunJheNeural", "", LT), "4_台台的": ("Algieba", TT, L4), "5_港腔國語": ("Umbriel", HM, LT), "6_香港廣東話夾英文": ("Puck", HK, LH), "7_香港廣東話_微軟": ("zh-HK-WanLungNeural", "", LH)}
def edge(t, v):
    """微軟的免費聲音（edge-tts 本來就裝好的）。"""
    import asyncio, edge_tts, subprocess
    async def go(): return b"".join([c["data"] async for c in edge_tts.Communicate(t, v, rate="+12%").stream() if c["type"] == "audio"])
    yield subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-f", "s16le", "-ar", "24000", "-ac", "1", "-"], input=asyncio.run(go()), capture_output=True).stdout
def one(k):
    v, B, L = WHO[k]; out, first = [], []
    for t in ["一二三四五六七"[int(k[0]) - 1] + "號。"] + L:
        for n in range(3):
            try:
                t0 = time.time(); c = []; f = None
                for x in (V.google_stream(t, {**CFG, "聲音": v, "語氣": B}) if B else edge(t, v)): f = f or time.time() - t0; c.append(x)
                a = trim(b"".join(c)); assert .25 < len(a) / 24000 < 2 + len(t) * .4, len(a) / 24000; break
            except Exception as e: err = e; time.sleep(3)
        else: return k, f"壞了 {err!r}"[:150], None
        out += [a, np.zeros(9600, "<i2")]; first.append(f)
    a = np.concatenate(out)
    with wave.open(str(H / "試聽" / f"{k}.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(a.tobytes())
    return k, f"{len(a) / 24000:.1f} 秒｜第一個聲音 {min(first[1:]):.1f}～{max(first[1:]):.1f} 秒", a
if __name__ == "__main__":
    with F.ThreadPoolExecutor(2) as ex: r = list(ex.map(one, WHO))
    for k, s, _ in r: print(k, WHO[k][0], s)
