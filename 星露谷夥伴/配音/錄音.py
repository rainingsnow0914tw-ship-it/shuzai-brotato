"""帳號設定和剪空白。帳號寫在 土豆模組/機器設定.json，不寫在程式裡。"""
import json, pathlib
import numpy as np
_G = json.loads((pathlib.Path(__file__).parents[2] / "遊戲攻略/土豆模組/機器設定.json").read_text(encoding="utf-8-sig"))["google"]
CFG = {"帳號": _G["帳號"], "專案": _G["專案"], "語言": "cmn-TW"}
def trim(pcm: bytes) -> np.ndarray:
    """剪掉頭尾的空白、音量拉到跟阿寶差不多（阿寶約 6400，小弟約 5000，不蓋過她）。"""
    a = np.frombuffer(pcm[:len(pcm) // 2 * 2], "<i2").astype(np.float32); f = 240; e = np.sqrt((a[:len(a) // f * f].reshape(-1, f) ** 2).mean(1)); on = np.where(e > max(120, e.max() * .03))[0]
    if len(on): a = a[max(0, on[0] * f - 960):min(len(a), on[-1] * f + 2880)]
    v = np.sqrt((a[np.abs(a) > 200] ** 2).mean()) if (np.abs(a) > 200).any() else 1; a = 30000 * np.tanh(a * 5400 / v / 30000); n = min(240, len(a)); a[:n] *= np.linspace(0, 1, n); a[-n:] *= np.linspace(1, 0, n); return a.astype("<i2")
