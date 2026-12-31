"""Minimal Gemini client (standard library only)."""
import json, os, random, sys, time, urllib.error, urllib.request
from pathlib import Path

RETRY_CODES = (429, 500, 503)
ATTEMPTS = 3


def env(name, default=None):
    if os.getenv(name):
        return os.environ[name]
    f = Path(".env")
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == name and value.strip():
                return value.strip().strip("\"'")
    return default


def error_message(e):
    raw = e.read().decode("utf-8", "replace")
    try:
        return json.loads(raw)["error"]["message"]
    except (ValueError, KeyError, TypeError):
        return raw[:500] or str(e.reason)


def ask_json(prompt, temperature=0.7):
    key = env("GEMINI_API_KEY") or sys.exit("Add GEMINI_API_KEY=... to .env")
    raw_models = env("GEMINI_MODELS") or env("GEMINI_MODEL", "gemini-3.5-flash-lite")
    models = [m.strip() for m in raw_models.split(",") if m.strip()] or ["gemini-3.5-flash-lite"]
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature, "responseMimeType": "application/json"}}
    data = json.dumps(body).encode()
    last_error = "no response"
    for i, model in enumerate(models):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        for attempt in range(ATTEMPTS):
            req = urllib.request.Request(url, data=data, headers={
                "Content-Type": "application/json", "x-goog-api-key": key})
            try:
                with urllib.request.urlopen(req, timeout=180) as resp:
                    out = json.load(resp)
                return json.loads(out["candidates"][0]["content"]["parts"][0]["text"])
            except urllib.error.HTTPError as e:
                last_error = f"HTTP {e.code}: {error_message(e)}"
                print(f"{model}: {last_error}", flush=True)
                if e.code in (401, 403):
                    sys.exit(last_error)
                if e.code not in RETRY_CODES:
                    break
            except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError) as e:
                last_error = f"{type(e).__name__}: {e}"
                print(f"{model}: bad response ({last_error})", flush=True)
            if attempt + 1 < ATTEMPTS:
                time.sleep(min(30.0, 2 ** attempt) + random.uniform(0, 1))
        if i + 1 < len(models):
            print(f"{model} failed, falling back to {models[i + 1]}...", flush=True)
    sys.exit(f"Gemini failed on all models ({', '.join(models)}): {last_error}")
