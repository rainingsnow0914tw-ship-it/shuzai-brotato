"""唸字：Google 的聲音。只留薯仔要用的部分。"""
import base64, datetime as dt, json, os, threading, urllib.request
from pathlib import Path
G_MODEL, G_VOICE, G_TIMEOUT, G_TONE = "gemini-2.5-flash-tts", "Puck", 12, ""
_GCRED = {}; _GLOCK = threading.Lock()
def _google_token(account: str) -> str:
    """那個帳號的通行證（一小時一張，快到期自己換）。她 12-28 在瀏覽器按過授權，存在 gcloud 自己的資料夾；這裡不存、不印。"""
    with _GLOCK:
        c = _GCRED.get(account)
        if c is None:
            import google.auth
            f = Path(os.environ.get("APPDATA", "")) / "gcloud" / "legacy_credentials" / account / "adc.json"
            c, _ = google.auth.load_credentials_from_file(str(f), scopes=["https://www.googleapis.com/auth/cloud-platform"])
            _GCRED[account] = c
        if not c.valid or (c.expiry and (c.expiry - dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)).total_seconds() < 300):
            from google.auth.transport.requests import Request
            c.refresh(Request())
        return c.token


def google_stream(text: str, g: dict):
    """整段話一次交給 Google，聲音邊做邊吐（PCM 24k 單聲道 16-bit）。
    不要改回一句一句分開做：12-28 試過，每段的口音濃淡不一樣，聽起來像換了人；第一段也要等 3～5 秒。"""
    body = {"contents": [{"role": "user", "parts": [{"text": f"{g.get('語氣') or G_TONE}\n\nText: {text}"}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                "languageCode": g.get("語言") or "cmn-TW", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": g.get("聲音") or G_VOICE}}}}}
    url = f"https://aiplatform.googleapis.com/v1/projects/{g['專案']}/locations/global/publishers/google/models/{G_MODEL}:streamGenerateContent?alt=sse"
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Authorization": "Bearer " + _google_token(g["帳號"]),
                                                                 "x-goog-user-project": g["專案"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=G_TIMEOUT) as r:
        for line in r:
            if line.startswith(b"data:") and b"inlineData" in line:
                for c in json.loads(line[5:]).get("candidates") or []:
                    for p in (c.get("content") or {}).get("parts") or []:
                        d = (p.get("inlineData") or {}).get("data")
                        if d:
                            yield base64.b64decode(d)


