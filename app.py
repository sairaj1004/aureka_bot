"""Flask API + widget. Run: python app.py  (env: AUREKA_ADMIN_TOKEN, AUREKA_LLM, AUREKA_URLS for refresh)."""
import os, time, threading, collections
from flask import Flask, request, jsonify, send_from_directory
from aureka import config
from aureka.service import Assistant

app = Flask(__name__)
bot = Assistant()
status = {"last_refresh": None, "last_stats": None, "running": False, "error": None}
_hits = collections.defaultdict(list)

def _startup():
    """Load the index at import time so gunicorn workers work too (not only `python app.py`)."""
    try: bot.load()
    except Exception as e: print("No index yet: run crawl.py then build_index.py", e)
    if os.environ.get("AUREKA_AUTO_REFRESH") == "1" and os.environ.get("AUREKA_URLS"):
        threading.Thread(target=_loop, daemon=True).start()

def limited(ip):
    now = time.time(); h = [t for t in _hits[ip] if now - t < 60]; _hits[ip] = h
    if len(h) >= config.RATE_LIMIT_PER_MIN: return True
    h.append(now); return False

@app.after_request
def cors(r):
    r.headers["Access-Control-Allow-Origin"] = os.environ.get("AUREKA_CORS", "*")
    r.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Admin-Token"
    r.headers["X-Content-Type-Options"] = "nosniff"
    return r

@app.route("/v1/health")
def health():
    return jsonify(ok=True, index_loaded=bot.index is not None, **bot.meta)

@app.route("/v1/chat", methods=["POST", "OPTIONS"])
def chat():
    if request.method == "OPTIONS": return ("", 204)
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0]
    if limited(ip): return jsonify(error="rate_limited"), 429
    d = request.get_json(silent=True) or {}
    if not isinstance(d.get("message"), str): return jsonify(error="message (string) required"), 400
    return jsonify(bot.chat(d["message"], d.get("session_id"), ip))

def _auth():
    t = config.ADMIN_TOKEN
    return bool(t) and request.headers.get("X-Admin-Token") == t

def do_refresh():
    if status["running"]: return
    status["running"] = True; status["error"] = None
    try:
        import crawl
        from aureka.urls import load_urls
        lst = load_urls(os.environ["AUREKA_URLS"])
        status["last_stats"] = crawl.crawl(lst)
        bot.build(); status["last_refresh"] = time.time()
    except Exception as e:
        status["error"] = str(e)
    finally:
        status["running"] = False

@app.route("/v1/admin/refresh", methods=["POST"])
def refresh():
    if not _auth(): return jsonify(error="unauthorized"), 401
    threading.Thread(target=do_refresh, daemon=True).start()
    return jsonify(started=True), 202

@app.route("/v1/admin/status")
def admin_status():
    if not _auth(): return jsonify(error="unauthorized"), 401
    return jsonify(status=status, index=bot.meta, next_auto_refresh_hours=config.REFRESH_HOURS)

@app.route("/widget.js")
def widget():
    return send_from_directory(os.path.dirname(__file__), "widget.js", mimetype="application/javascript")

def _loop():
    while True:
        time.sleep(config.REFRESH_HOURS * 3600); do_refresh()

@app.route("/")
@app.route("/demo")
def demo():
    return send_from_directory(os.path.dirname(os.path.abspath(__file__)), "demo.html")

_startup()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
