"""薯仔一天花多少：腦＋現場唸的聲音＋考試，全部同一本帳。寫死一天 5 美元、一個月 60 美元。滿了就只剩口令和錄好的短句。"""
import json, pathlib, sys, time
F = pathlib.Path(__file__).with_name("帳本.jsonl"); CAP, MONTH = 5.0, 60.0; HOLD = 0.03          # 快滿時先留一次的量，不要超過
P = {"claude-sonnet-5-6": (2.0, 10.0, 0.1, 2.5), "claude-haiku-5-5": (0.1, 0.5, 0.01, 0.125), "claude-sonnet-5-5": (2.0, 10.0, 0.1, 2.5)}; VOICE = 25 * 10 / 1e6          # 唸一秒約 0.00025 美元（估的，跟家裡錄音那支同一個算法）
DAY = {"2026-12-31": 8.0}          # 只有這一天放寬；其他日子照 CAP
def cap() -> float: return DAY.get(time.strftime("%Y-%m-%d"), CAP)
def add(what, usd, **k):
    with open(F, "a", encoding="utf-8") as f: f.write(json.dumps({"t": time.strftime("%Y-%m-%d %H:%M:%S"), "事": what, "usd": round(usd, 6), **k}, ensure_ascii=False) + "\n")
def brain(model, u):
    g = lambda k: int(getattr(u, k, 0) or 0); p = P[model]; add("腦", (g("input_tokens") * p[0] + g("output_tokens") * p[1] + g("cache_read_input_tokens") * p[2] + g("cache_creation_input_tokens") * p[3]) / 1e6, 進=g("input_tokens"), 出=g("output_tokens"), 快取=g("cache_read_input_tokens"))
def month() -> float: return today(7)
def today(n: int = 10) -> float:
    """讀不到帳就當作花滿，寧可不花。"""
    if not F.exists(): return 0.0
    try: d = time.strftime("%Y-%m-%d")[:n]; return sum(x["usd"] for x in map(json.loads, F.read_text(encoding="utf-8").splitlines()) if x["t"][:n] == d)
    except (OSError, ValueError, KeyError): return 9e9
def ok() -> bool: return today() + HOLD <= cap() and month() + HOLD <= MONTH
def low() -> bool:
    """快花完了（剩一成）：先在商店講一聲，不要講到一半沒聲音。"""
    return today() > cap() * .9 or month() > MONTH * .95
if __name__ == "__main__": print(f"今天花了 ${today():.4f}，上限 ${cap()}；這個月 ${month():.4f}，上限 ${MONTH}")
