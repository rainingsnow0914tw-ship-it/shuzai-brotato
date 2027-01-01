"""耳朵：整支借星露谷的 耳朵.py，不改它。用語音助手的 venv 跑。跟原本不同的三件事：
1. 安靜 0.35 秒就算講完（原本 0.75），打怪要快。
2. 短口令常被「把握不夠」丟掉：聽到的字剛好是口令或在叫他名字，就算把握低也收。
3. 遊戲一直在響時，聲音不會真的安靜：人聲停了就切，不等背景安靜（門檻調過，見 聲音/考吵鬧.py）。"""
import pathlib, sys
H = pathlib.Path(__file__).parent
sys.path[:0] = [str(H.parents[1] / "星露谷夥伴"), str(H)]; sys.dont_write_bytecode = True
import 耳朵, 口令, 誰在講話, faster_whisper
耳朵.END_S, 耳朵.MIN_S = 0.35, 0.25; TRIO = "--三人" in sys.argv
CLOUD = "--雲" in sys.argv          # 雲耳：不在這裡聽寫，把那幾秒聲音存成暫存檔交給 隊友.py 送 Gemini（雲耳.py），用不到顯示卡
class C:
    def __init__(self, *a, **k): pass
    def transcribe(self, a, **k):
        import tempfile, time, types, wave, numpy as np
        if len(a) == 16000 and not a.any() or float((a ** 2).mean()) ** .5 < .003: return iter([]), None
        d = pathlib.Path(tempfile.gettempdir()) / "薯仔耳朵"; d.mkdir(exist_ok=True); f = d / f"{time.time():.3f}.wav"
        for x in d.glob("*.wav"):
            if time.time() - x.stat().st_mtime > 60: x.unlink(missing_ok=True)
        with wave.open(str(f), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
        return iter([types.SimpleNamespace(text="【聲音】" + str(f) + 誰在講話.TAG.get(誰在講話.who(a), ""), avg_logprob=0.0, no_speech_prob=0.0, compression_ratio=1.0)]), None
class M(faster_whisper.WhisperModel):
    def transcribe(self, a, **k):
        vol = float((a ** 2).mean()) ** .5
        if vol < .003 and len(a) != 16000: return iter([]), None          # 太小聲＝沒人講話，聽寫會自己編「字幕志願者」「感謝觀看」（12-31 量的：真人 .014～.041，編的都在 .002 以下）
        if TRIO: k.setdefault("hotwords", "Jimmy 薯仔")          # 三人版：先告訴耳朵有這兩個名字
        s, i = super().transcribe(a, **k); s = list(s); t = "".join(x.text for x in s)
        if __import__("re").search(r"字幕|志[願愿]者|李宗盛|杨茜茜|[謝谢感]{2}(?:觀|观|大家|收)|[訂订][閱阅]|點贊|点赞|明鏡|明镜|Amara|[優优]{2}独播|獨播|YoYo|Exclusive", t): return iter([]), i          # 聽寫自己編的
        if t and vol > .008:          # 真的有人在講：原本把握 -0.8 以下整句丟掉，司機先生平常就在 -0.5～-0.8，稍微遠一點就不見了
            import dataclasses
            print(f"把握 {[round(x.avg_logprob, 2) for x in s]} 音量 {vol:.3f} 字數 {len(t)}", file=sys.stderr, flush=True)          # 只留數字，不留內容
            good = [x for x in s if x.avg_logprob > -1.35 and x.compression_ratio < 2.2]
            if not good and vol > .012 and 16000 * .9 < len(a) < 16000 * 8: good = [dataclasses.replace(s[0], text="【聽不清楚】", compression_ratio=1.0)]          # 有人在講，可是聽不出來：讓他去問
            s = [dataclasses.replace(x, avg_logprob=min(0.0, x.avg_logprob + 1.4), no_speech_prob=0.0) for x in good]
        if t and len(a) < 16000 * 5:
            r = 口令.understand(t)
            if r["叫名字"] or not r["問腦"]:
                import dataclasses
                s = [dataclasses.replace(x, avg_logprob=0.0, no_speech_prob=0.0, compression_ratio=1.0) if x.compression_ratio < 2.2 else x for x in s]
        if s and t:          # 聽聲音高低猜是誰，貼在最後一段後面
            try: k = 誰在講話.TAG.get(誰在講話.who(a), "")
            except Exception: k = ""
            if k:
                import dataclasses
                s[-1] = dataclasses.replace(s[-1], text=s[-1].text + k)
        return iter(s), i
faster_whisper.WhisperModel = C if CLOUD else M
耳朵.main()
