"""Tests ONE Gemini model through the OpenAI-compatible endpoint (each test uses 1 of your 20 daily calls for that model).
Usage:  python test_gemini.py gemini-3.1-flash-lite
Needs OPENAI_API_KEY set in this window (your Gemini key)."""
import os, sys, requests
key = os.environ["OPENAI_API_KEY"]
if len(sys.argv) < 2:
    r = requests.get("https://generativelanguage.googleapis.com/v1beta/models", params={"key": key, "pageSize": 200}, timeout=30)
    names = [m["name"].split("/")[-1] for m in r.json().get("models", []) if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in m["name"] and "tts" not in m["name"] and "image" not in m["name"]]
    print("Text flash models:", names); print("\nNow run:  python test_gemini.py <model-name>"); raise SystemExit
m = sys.argv[1]
try:
    r = requests.post("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", headers={"Authorization": "Bearer " + key}, timeout=120,
                      json={"model": m, "max_tokens": 300, "messages": [{"role": "user", "content": "Say hello in Hindi in one line."}]})
    try: txt = r.json()["choices"][0]["message"]["content"][:80]
    except Exception: txt = r.text[:300].replace("\n", " ")
    print(m, "status", r.status_code, "|", txt)
    if r.ok: print(">>> works. Use:  $env:AUREKA_OPENAI_MODEL=\"%s\"" % m)
except Exception as e:
    print(m, "ERROR", type(e).__name__, str(e)[:150])
