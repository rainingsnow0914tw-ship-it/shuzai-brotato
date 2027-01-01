"""她玩的時候錄影。
12-31 起開遊戲就自動錄，每 20 分鐘存一段；她說「停止錄影」這次就不錄了。永遠不要自動錄：放一個 不要自動錄.txt。
資料夾名字有「自動」的，全部加起來超過 40 GB 就從最舊的清掉；要留的在裡面放一個 留.txt。
畫面：只拍遊戲那個視窗（被別的視窗蓋住也只會拍到遊戲）。聲音：只有她跟阿寶他們講的話、AI 講的話，不錄整台電腦的聲音；她跟別人講的不留。
存在 魔改版短片/實況/<日期時間>/：影片.mkv、有聲.mp4、她_*.wav。只在這台電腦，不會自己上傳。"""
from __future__ import annotations
import base64, json, os, pathlib, shutil, subprocess, threading, time, wave
CUT, CAP = float(os.environ.get("ABAO_CUT") or 1200), 40 * 2 ** 30
HERE = pathlib.Path(__file__).parent; ROOT = pathlib.Path(os.environ.get("ABAO_REC") or HERE / "魔改版短片" / "實況"); FLAG = pathlib.Path(os.environ.get("ABAO_RECFLAG") or HERE / "錄影中.txt")
FFMPEG = str(next(iter(sorted((pathlib.Path.home() / "AppData/Local/Microsoft/WinGet/Packages").glob("Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe"))), "ffmpeg"))
class 攝影機:
    def __init__(self, log=lambda o: None): self.log, self.p, self.dir, self.t0, self.ev, self.pend, self.at, self.lk = log, None, None, 0.0, [], [], 0.0, threading.Lock(); self.nope, self.tries, self.busy = False, 0, False; FLAG.unlink(missing_ok=True)
    @property
    def on(self) -> bool: return bool(self.p and self.p.poll() is None)
    def start(self, title: str = "^Stardew Valley", auto: bool = False) -> str:
        self.nope = False
        if self.on: return "一直都有在錄喔，放心玩。"
        d, p = self.open(title, auto); t0 = time.time(); time.sleep(1.2)
        if p.poll() is not None: e = (d / "ffmpeg.txt").read_text(errors="replace")[-200:]; self.log({"錄影沒開成": e}); shutil.rmtree(d, ignore_errors=True); return "攝影機打不開耶，等一下再試一次。"
        with self.lk: self.dir, self.p, self.t0, self.ev, self.pend, self.at = d, p, t0, [], [], 0.0
        FLAG.write_text(str(d), encoding="utf-8"); self.log({"開始錄影": d.name}); return "開始錄囉！要停就說「停止錄影」。"
    def auto(self, quiet: bool) -> None:
        """每幾秒叫一次：沒在錄就開，錄滿一段就趁沒人講話換下一段。"""
        if self.nope or self.busy or self.tries >= 3 or FLAG.with_name("不要自動錄.txt").exists(): return
        if self.on and (time.time() - self.t0 < CUT or not quiet): return
        self.busy = True; threading.Thread(target=self._auto, daemon=True).start()
    def _auto(self) -> None:
        try:
            if self.on: self.stop(True)
            elif self.p: self.log({"錄影自己斷了": self.dir.name}); self.stop(True); self.tries += 1
            if not self.nope and not self.start(auto=True).startswith("開始"): self.tries += 1
            self.clean()
        except Exception as e: self.tries += 1; self.log({"自動錄影出錯": repr(e)[:200]})
        finally: self.busy = False
    def clean(self) -> None:
        ds = sorted((d for d in ROOT.glob("*_自動") if d.is_dir() and d != self.dir and not (d / "留.txt").exists()), key=lambda d: d.stat().st_mtime); size = {d: sum(f.stat().st_size for f in d.glob("*")) for d in ds}; total = sum(size.values())
        for d in ds:
            if total <= CAP: break
            total -= size[d]; shutil.rmtree(d, ignore_errors=True); self.log({"清掉最舊的錄影": d.name})
    def open(self, title: str, auto: bool):
        dd = ROOT / (time.strftime("%m%d_%H%M%S") + ("_自動" if auto else "")); dd.mkdir(parents=True, exist_ok=True)
        src = f"gfxcapture=window_title='{title}':capture_cursor=0:max_framerate=30,hwdownload,format=bgra,scale='min(1920,iw)':-2,format=yuv420p"
        return dd, subprocess.Popen([FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi", "-i", src, "-c:v", "h264_nvenc", "-preset", "p4", "-cq", "24", "-g", "60", str(dd / "影片.mkv")], stdin=subprocess.PIPE, stderr=open(dd / "ffmpeg.txt", "w"), creationflags=0x08000000)
    def stop(self, auto: bool = False) -> str:
        if not auto: self.nope = True
        FLAG.unlink(missing_ok=True)
        if not self.p: return "現在沒有在錄喔。"
        d, ev, p, t0 = self.dir, list(self.ev), self.p, self.t0; self.p = None; sec = time.time() - t0
        try: p.communicate(b"q", timeout=8)
        except Exception: p.terminate()
        threading.Thread(target=self.mix, args=(d, ev, t0, sec), daemon=False).start(); self.log({"停止錄影": d.name, "秒": round(sec)}); return "停囉，存好了。想再錄就說「開始錄影」。"
    def out(self, o: dict) -> None:
        """AI 送去喇叭的聲音，順手留一份。"""
        if self.on and "pcm" in o:
            with self.lk: self.pend.append(base64.b64decode(o["pcm"]))
        elif "stop" in o:
            with self.lk: self.pend.clear()
    def mouth(self, on: bool) -> None:
        if not self.on: return
        if on: self.at = time.time(); return
        with self.lk: a = b"".join(self.pend); self.pend.clear()
        n = int(max(0, time.time() - self.at) * 48000) // 2 * 2
        if self.at and a: self.ev.append((self.at, a[:n + 9600], 24000))
    def settle(self, t0: float, mine: bool, text: str = "") -> None:
        """一句處理完：是跟他講的才留，不是就刪掉。"""
        if not self.dir: return
        for f in self.dir.glob("她_*.wav"):
            t = float(f.stem[2:]);
            if t >= t0 - .15 and f.name not in {e[3] for e in self.ev if len(e) > 3}:
                if mine: self.ev.append((t, f.read_bytes()[44:], 16000, f.name))
                else: f.unlink(missing_ok=True)
        if mine:
            with open(self.dir / "台詞.jsonl", "a", encoding="utf-8") as g: g.write(json.dumps({"秒": round(t0 - self.t0, 1), "她": text}, ensure_ascii=False) + "\n")
    def mix(self, d, ev, t0, sec) -> None:
        import numpy as np
        try:
            keep = {e[3] for e in ev if len(e) > 3}
            for f in d.glob("她_*.wav"):
                if f.name not in keep: f.unlink(missing_ok=True)                 # 沒處理到的（跟別人講的、聽不清楚的）不留
            a = np.zeros(int((sec + 2) * 24000), np.float32)
            for e in ev:
                x = np.frombuffer(e[1][:len(e[1]) // 2 * 2], "<i2").astype(np.float32)
                if e[2] != 24000: x = np.interp(np.arange(0, len(x), e[2] / 24000), np.arange(len(x)), x)
                loud = x[np.abs(x) > 250]; x = x * min(8, 5200 / max(1, np.sqrt((loud ** 2).mean()))) if len(loud) else x; j = max(0, int((e[0] - t0) * 24000)); k = min(len(x), len(a) - j)
                if k > 0: a[j:j + k] += x[:k]
            with wave.open(str(d / "聲音.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes((np.tanh(a / 28000) * 28000).astype("<i2").tobytes())
            subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(d / "影片.mkv"), "-i", str(d / "聲音.wav"), "-c:v", "copy", "-c:a", "aac", "-shortest", str(d / "有聲.mp4")], check=True, creationflags=0x08000000)
            if (d / "有聲.mp4").stat().st_size > (d / "影片.mkv").stat().st_size * .9: (d / "影片.mkv").unlink(); (d / "聲音.wav").unlink()      # 有聲的那份畫面一模一樣，不用留兩份
            self.log({"錄影剪好聲音": d.name, "句": len(ev)})
        except Exception as e: self.log({"錄影配聲音出錯": repr(e)[:200]})
