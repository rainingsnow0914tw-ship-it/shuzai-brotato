"""依音高分辨講者的功能，這一版沒有開。要自己做，就讓 who() 回傳名字，TAG 加上記號。"""
TAG = {}
def who(x, sr=16000): return ""
def split(t):
    for k, v in TAG.items():
        if v in t: return t.replace(v, "").strip(), k
    return t, ""
