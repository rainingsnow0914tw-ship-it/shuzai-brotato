"""讓 Gemini 直接聽聲音、一次做完「聽寫＋回答」。
為什麼：本機聽寫會把話聽歪，再拿歪的字去想，就答非所問；而且不用顯示卡。01-01 量過：14 句中位 2.1 秒。
只有遊戲在最前面時才送；只送有人講話的那幾秒；不存在 Google 那邊的檔案區。"""
import base64, io, json, pathlib, wave
import 帳, 薯仔腦 as B, 外面
EAR = """

# 這次你直接聽到他的聲音
附的是剛錄到的一小段聲音，講話的人多半講國語（帶廣東腔）或廣東話；遊戲在響，會有雜音，也可能錄到你自己或 Jimmy 的聲音。
- heard：照他講的原話寫，廣東話就用廣東話字。沒有人講話、只有雜音或遊戲聲，就留空字串，其他欄位 keep，say 留空。聽不清楚的地方不要猜，寫你聽到的部分。
- 不要寫開場或解釋。被切成半句時，接著【剛剛】的話一起想。
- to：這句是講給誰的。叫誰就填誰；沒叫名字，看【剛剛】他在跟誰講話，延續那個人；跟旁邊的人講家事、講電話，填 沒有，say 留空。
- say：接他講的那件事就好；聽不清楚就請他再講一次。**他沒問買什麼，就不要順便推銷店裡的東西**（進商店另外會講一次）。"""
def schema(jim): p = {"heard": {"type": "string"}, "to": {"type": "string", "enum": ["薯仔", "Jimmy", "沒有"] if jim else ["薯仔", "沒有"]}, **B.SCHEMA["properties"]}; return {**B.SCHEMA, "required": list(p), "properties": p, "propertyOrdering": list(p)}
def hear(wav: bytes, now: str, memo: str, hist: list, who: str = "") -> dict:
    import sys, urllib.request; sys.path.insert(0, str(B.H / "聲音")); import 試音 as S
    sysm = B.rules("【打怪中】" not in now[:12]) + EAR
    if B.JIM: import Jimmy; sysm += "\n- to 是 Jimmy 的時候，say 要換成 Jimmy 的口氣來講（其他欄位照填，pos 和 pick 是叫 Jimmy 做的）：\n" + Jimmy.SYS
    ask = f"【外面】{外面.world()}\n\n【遊戲現況】\n{now[:3500] or '（讀不到）'}\n\n【小本本】\n{memo[:900]}\n\n【剛剛】\n" + "\n".join(f"他：{a}\n{B.said(b)}" for a, b in hist[-6:]) + "\n\n他現在說（聽附的聲音）："
    g = S.CFG; b = {"systemInstruction": {"parts": [{"text": sysm}]}, "contents": [{"role": "user", "parts": [{"text": ask}, {"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(wav).decode()}}]}],
                    "generationConfig": {"maxOutputTokens": 1200, "thinkingConfig": {"thinkingLevel": "minimal"}, "responseMimeType": "application/json", "responseJsonSchema": schema(B.JIM)}}
    r = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://aiplatform.googleapis.com/v1/projects/{g['專案']}/locations/global/publishers/google/models/gemini-helium:generateContent", json.dumps(b).encode(), {"Authorization": "Bearer " + S.V._google_token(g["帳號"]), "x-goog-user-project": g["專案"], "Content-Type": "application/json"}), timeout=9).read())
    u = r.get("usageMetadata", {}); i, o, c = u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0), u.get("cachedContentTokenCount", 0); 帳.add("雲耳", ((i - c) * 1.5 + c * .075 + o * 7.5) / 1e6, 進=i, 出=o, 快取=c)
    x = json.loads("".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"] if not p.get("thought"))); x["say"], x["heard"] = x["say"].strip()[:90], x["heard"].strip(); return x
