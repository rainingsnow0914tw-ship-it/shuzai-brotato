"""耳朵＋嘴巴：麥克風一直聽，聽到一句話就在本機顯示卡上轉成字，從 stdout 送出去。
用 自己的 venv 跑（那裡有 faster-whisper 和 sounddevice）。錄音只留在記憶體，轉完就丟，不存檔、不上網。
stdin：{"pcm": base64 24k, "g": 第幾句}…{"end":1, "g":…} 播一句｜{"stop":1, "g": n} 比第 n 句舊的全部丟掉、馬上閉嘴｜{"wav": 路徑} 測試用，當成麥克風聽到的｜{"quit":1}
stdout：{"ready":1}｜{"text":…, "sec":…, "ms":…, "t0": 開始講的時刻}｜{"mouth": 1 開口／0 講完}
講話時照樣聽；聽到的是不是自己，由 腦.py 分。"""
import base64, collections, json, os, queue, sys, threading, time
import numpy as np, sounddevice as sd
SR, HOP = 16000, 512                         # 32 毫秒一格（silero 的大小）
ON, OFF = 0.55, 0.35                         # 像人聲／不像人聲的界線
END_S, MAX_S, PRE_S, MIN_S = 0.75, 15.0, 0.4, 0.45
# 不給提示句：12-29 實測，給了「阿寶，種田、釣魚」這種提示，聽到風聲音樂會把提示當成聽到的話唸回來
out_lock = threading.Lock()
import os, pathlib, wave
FLAG = pathlib.Path(os.environ.get("ABAO_RECFLAG") or pathlib.Path(__file__).with_name("錄影中.txt"))
def say(o):
    with out_lock: sys.stdout.write(json.dumps(o, ensure_ascii=False) + "\n"); sys.stdout.flush()
class Vad:
    """一格一格判斷像不像人聲（faster-whisper 內附的 silero）。"""
    def __init__(self):
        from faster_whisper.vad import get_vad_model
        self.m = get_vad_model(); self.tail = np.zeros(SR // 2, np.float32)
    def __call__(self, x):
        a = np.concatenate([self.tail, x]); self.tail = a[-SR // 2:]
        n = len(a) // HOP * HOP
        p = np.asarray(self.m(a[-n:])).reshape(-1)
        return float(p[-max(1, len(x) // HOP):].max())
class Seg:
    """切句子：開始像人聲就收，安靜 0.75 秒算講完。"""
    def __init__(self, vad): self.vad, self.pre, self.buf, self.quiet, self.voiced, self.on = vad, collections.deque(maxlen=max(1, int(PRE_S * SR / (HOP * 4)))), [], 0.0, 0.0, False
    def feed(self, x):
        p, d = self.vad(x), len(x) / SR
        if not self.on:
            if p >= ON: self.on, self.buf, self.quiet, self.voiced = True, list(self.pre) + [x], 0.0, d
            self.pre.append(x); return None
        self.buf.append(x)
        if p < OFF: self.quiet += d
        else: self.quiet = 0.0; self.voiced += d
        if self.quiet >= END_S or len(self.buf) * d > MAX_S:
            a, v = np.concatenate(self.buf), self.voiced; self.on, self.buf = False, []; self.pre.clear()
            return a if v >= MIN_S else None
        return None
def mouth_loop(talk, cut, say, open_out):
    """嘴巴。talk 裡是 (第幾句, 聲音或 None＝這句講完)；cut[0] 以前的句子一律不播。
    原本叫停之後，舊句子已經排進來的聲音還是會播完，新句子的開頭又可能被當成舊的吃掉；
    現在每一段聲音都帶著句子編號，新的一句到了，舊的不管排了多少都直接丟。"""
    while True:
        g, c = talk.get()
        if g < 0: return                                  # 測試用：收工
        if c is None or g < cut[0]: continue
        cur = g; say({"mouth": 1})
        try:
            with open_out() as o:
                while True:
                    if c is not None and g >= cut[0]:
                        for i in range(0, len(c), 4800):                 # 一次 0.1 秒，叫停就停
                            if g < cut[0]: break
                            o.write(np.frombuffer(c[i:i + 4800], "<i2").reshape(-1, 1).copy())
                    try: g, c = talk.get(timeout=15 if cur >= cut[0] else 0.3)
                    except queue.Empty: break
                    if g < 0: talk.put((g, c)); break
                    if c is None:
                        if g >= cur: break                # 這一句講完了
                        continue                          # 舊句子遲到的「講完」記號，不理
                    cur = max(cur, g)
                if cur >= cut[0]: o.write(np.zeros((3600, 1), "int16"))
        except Exception as e: print("播不出來", repr(e)[:120], file=sys.stderr)
        say({"mouth": 0})
def main():
    try:
        from voxpress.stt import _ensure_cuda_libs_in_path; _ensure_cuda_libs_in_path()
    except Exception: pass
    from faster_whisper import WhisperModel
    try: model = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cuda", compute_type="int8_float16", local_files_only=True)
    except Exception as e: print("顯示卡用不了，改用處理器：", repr(e)[:120], file=sys.stderr); model = WhisperModel("Systran/faster-whisper-small", device="cpu", compute_type="int8", local_files_only=True)
    def stt(a):
        s, info = model.transcribe(a, language="zh", vad_filter=False, beam_size=3, condition_on_previous_text=False, no_speech_threshold=0.6)
        return "".join(x.text for x in s if x.avg_logprob > -0.8 and x.no_speech_prob < 0.6 and x.compression_ratio < 2.2).strip()
    stt(np.zeros(SR, np.float32))
    mic, jobs, talk = queue.Queue(), queue.Queue(), queue.Queue()
    def worker():
        while True:
            a, at = jobs.get(); t = time.time()
            try: tx = stt(a)
            except Exception as e: print("轉字失敗", repr(e)[:120], file=sys.stderr); continue
            try:      # 她說「開始錄影」以後才有這個檔：把這一句留在錄影的資料夾（是不是跟他講的，腦那邊判完，不是就刪掉）
                if tx and FLAG.exists():
                    with wave.open(str(pathlib.Path(FLAG.read_text(encoding="utf-8")) / f"她_{at - len(a) / SR:.2f}.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
            except Exception as e: print("錄影留聲音", repr(e)[:120], file=sys.stderr)
            if tx: say({"text": tx.replace("Ｂ", ""), "t0": at - len(a) / SR, "sec": round(len(a) / SR, 1), "ms": round((time.time() - t) * 1000)})
    cut, last_g = [0], [0]
    def mouth(): mouth_loop(talk, cut, say, lambda: sd.OutputStream(samplerate=24000, channels=1, dtype="int16", latency="low"))
    def ears():
        seg = Seg(Vad())
        while True:
            x = mic.get()
            a = seg.feed(x)
            if a is not None: jobs.put((a, time.time()))          # 講完的時刻要在這裡記：排隊等轉字時才記，會晚好幾秒，回音就認不出來
    for f in (worker, mouth, ears): threading.Thread(target=f, daemon=True).start()
    st = None
    if "--no-mic" not in sys.argv:
        st = sd.InputStream(samplerate=SR, channels=1, dtype="float32", blocksize=HOP * 4, callback=lambda d, n, t, s: mic.put(d[:, 0].copy())); st.start()
    say({"ready": 1})
    for l in sys.stdin:
        try: o = json.loads(l)
        except ValueError: continue
        if "pcm" in o: last_g[0] = max(last_g[0], o.get("g", last_g[0])); talk.put((o.get("g", last_g[0]), base64.b64decode(o["pcm"])))
        elif "end" in o: talk.put((o.get("g", last_g[0]), None))
        elif "stop" in o: cut[0] = max(cut[0], o.get("g", last_g[0] + 1))
        elif "wav" in o:
            import av
            r = av.AudioResampler(format="flt", layout="mono", rate=SR); a = []
            with av.open(o["wav"]) as c:
                for f in c.decode(audio=0): a += [y.to_ndarray().reshape(-1) for y in r.resample(f)]
            a = np.concatenate(a + [np.zeros(SR * 2, np.float32)]).astype(np.float32)
            for i in range(0, len(a) - HOP * 4, HOP * 4): mic.put(a[i:i + HOP * 4])
        elif "quit" in o: break
    os._exit(0)
if __name__ == "__main__": main()
