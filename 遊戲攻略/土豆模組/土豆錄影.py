"""錄影：借星露谷的 錄影.py，不改它。每 20 分鐘一段，超過 20 GB 從最舊的清；要留的在那段資料夾放一個 留.txt。只在這台電腦。
有聲.mp4 裡聲音分開放：第 1 軌薯仔、第 2 軌司機先生、第 3 軌遊戲（要打開 Windows 的「立體聲混音」才有；電腦喇叭放出來的全部，霄在講話也會進去）。剪片軟體可以分開調。
刪掉人聲：刪掉錄影裡的人聲.cmd（全部），或叫薯仔「不要錄」（那一段）。"""
import os, pathlib, subprocess, sys, threading, time, wave
import numpy as np
H = pathlib.Path(__file__).parent; os.environ["ABAO_REC"] = str(H / "錄影"); os.environ["ABAO_RECFLAG"] = str(H / "錄影中.txt")
sys.path.insert(0, str(H.parents[1] / "星露谷夥伴"))
import 錄影
錄影.CAP = 20 * 2 ** 30
def mixdev() -> str:
    """電腦裡「錄自己放出來的聲音」那個裝置叫什麼；沒有就回空的（那就沒有遊戲聲那一軌）。"""
    import re
    t = subprocess.run([錄影.FFMPEG, "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"], capture_output=True, creationflags=0x08000000).stderr.decode("utf-8", "replace")
    return next((m for m in re.findall(r'"([^"@]+)" \(audio\)', t) if re.search("混音|Stereo Mix", m)), "")
def wav(f, a):
    with wave.open(str(f), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes((np.tanh(a / 28000) * 28000).astype("<i2").tobytes())
WHOLE = bool(__import__("json").loads((H / "隊友設定.json").read_text(encoding="utf-8")).get("整場都錄"))
class 機(錄影.攝影機):
    mute = False          # 他說過不要錄
    game = None
    def start(self, title="^Brotato", auto=False): return super().start(title, auto)          # 原本預設找星露谷的視窗（12-31 真的開才發現）
    def open(self, title, auto):
        d, p = super().open(title, auto); self.gt = time.time()
        dev = mixdev()
        if not dev: self.game = None; return d, p          # 12-31：這台的「立體聲混音」是關著的，要玩家同意才打開，先沒有遊戲聲
        try: self.game = subprocess.Popen([錄影.FFMPEG, "-y", "-loglevel", "error", "-f", "dshow", "-i", "audio=" + dev, "-ac", "2", "-c:a", "aac", "-b:a", "128k", str(d / "遊戲聲.m4a")], stdin=subprocess.PIPE, stderr=open(d / "遊戲聲.txt", "w"), creationflags=0x08000000)
        except OSError: self.game = None
        return d, p
    def stop(self, auto=False):
        g, self.game = self.game, None
        if g:
            try: g.communicate(b"q", timeout=5)
            except Exception: g.terminate()
        return super().stop(auto)
    def settle(self, t0, mine, text="", drop=False):
        """整場都錄時，不是跟他講的也留聲音，但不寫字幕；drop（切去別的視窗時講的）一定刪。"""
        if not WHOLE or mine or drop: return super().settle(t0, mine and not drop, text)
    def forget(self):
        self.mute = True; self.ev = [e for e in self.ev if len(e) < 4]
        for f in self.dir.glob("她_*.wav"): f.unlink(missing_ok=True)
    def mix(self, d, ev, t0, sec):
        try:
            keep = {e[3] for e in ev if len(e) > 3}
            if WHOLE and not self.mute:          # 慘叫、笑聲聽不出字，也沒人處理過，一起放進去
                more = [(float(f.stem[2:]), f.read_bytes()[44:], 16000, f.name) for f in d.glob("她_*.wav") if f.name not in keep]; ev = sorted([*ev, *more], key=lambda e: e[0]); keep |= {e[3] for e in more}
            for f in d.glob("她_*.wav"):
                if f.name not in keep: f.unlink(missing_ok=True)
            T = [np.zeros(int((sec + 2) * 24000), np.float32) for _ in range(2)]
            for e in ev:
                x = np.frombuffer(e[1][:len(e[1]) // 2 * 2], "<i2").astype(np.float32); a = T[1 if len(e) > 3 else 0]
                if e[2] != 24000: x = np.interp(np.arange(0, len(x), e[2] / 24000), np.arange(len(x)), x)
                j = max(0, int((e[0] - t0) * 24000)); k = min(len(x), len(a) - j)
                if k > 0: a[j:j + k] += x[:k]
            wav(d / "薯仔.wav", T[0]); wav(d / "司機.wav", T[1]); g = d / "遊戲聲.m4a"; has = g.exists() and g.stat().st_size > 5000; f = 錄影.FFMPEG
            r = subprocess.run([f, "-y", "-loglevel", "error", "-i", str(d / "影片.mkv"), "-i", str(d / "薯仔.wav"), "-i", str(d / "司機.wav"), *(["-i", str(g)] if has else []), "-map", "0:v", "-map", "1:a", "-map", "2:a", *(["-map", "3:a"] if has else []), "-c:v", "copy", "-c:a", "aac", "-metadata:s:a:0", "title=薯仔", "-metadata:s:a:1", "title=司機先生", *(["-metadata:s:a:2", "title=遊戲"] if has else []), "-t", f"{sec:.1f}", str(d / "有聲.mp4")], creationflags=0x08000000)
            if r.returncode == 0 and (d / "有聲.mp4").stat().st_size > (d / "影片.mkv").stat().st_size * .9: [(d / n).unlink(missing_ok=True) for n in ("影片.mkv", "薯仔.wav", "司機.wav", "遊戲聲.m4a")]; [x.unlink() for x in d.glob("她_*.wav")]
            self.log({"錄影剪好": d.name, "句": len(ev)})
        except Exception as e: self.log({"錄影配聲音出錯": repr(e)[:200]})
if __name__ == "__main__" and sys.argv[1:] == ["刪他的聲音"]:
    n = 0
    for d in 錄影.ROOT.glob("*"):
        [x.unlink() for x in [*d.glob("她_*.wav"), *d.glob("司機.wav")]]; v = d / "有聲.mp4"
        if v.exists():
            t = d / "新.mp4"; k = subprocess.run([錄影.FFMPEG, "-y", "-loglevel", "error", "-i", str(v), "-map", "0:v", "-map", "0:a:0", "-map", "0:a:2?", "-c", "copy", str(t)]).returncode
            if k == 0: t.replace(v); n += 1
    print("刪好了", n, "段（留下畫面、薯仔和遊戲的聲音）")
