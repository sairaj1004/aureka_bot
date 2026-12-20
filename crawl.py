"""Polite, resumable crawler. Conditional GET (ETag / Last-Modified) + content hash, so a 24h re-crawl is cheap.
Usage: python crawl.py urls.csv [--out data/pages.jsonl] [--workers 4] [--delay 0.3] [--allow-host localhost]
Run it where the site is reachable (your computer / the AWS sandbox)."""
import argparse, json, time, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
from aureka import config, urls as U
from aureka.extract import extract

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

def crawl(url_list, out=config.PAGES_FILE, state_file=config.STATE_FILE, workers=4, delay=0.3, timeout=20):
    out, state_file = Path(out), Path(state_file)
    out.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    old = {}
    if out.exists():
        for l in open(out, encoding="utf-8"):
            if l.strip():
                p = json.loads(l); old[p["url"]] = p
    sess = requests.Session(); sess.headers.update({"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8", "Accept-Language": "en-IN,en;q=0.9"})
    why = {}
    lock = threading.Lock(); stats = {"new": 0, "changed": 0, "unchanged": 0, "failed": 0, "gone": 0}
    results = {}

    def one(u):
        time.sleep(delay)
        h = {}
        st = state.get(u, {})
        if u in old:
            if st.get("etag"): h["If-None-Match"] = st["etag"]
            if st.get("lm"): h["If-Modified-Since"] = st["lm"]
        for attempt in range(3):
            try:
                r = sess.get(u, headers=h, timeout=timeout)
                break
            except requests.RequestException as e:
                err = type(e).__name__ + ": " + str(e)[:150]
                time.sleep(1 + attempt)
        else:
            with lock:
                stats["failed"] += 1; results[u] = old.get(u); why[err] = why.get(err, 0) + 1
            return
        with lock:
            if r.status_code == 304 and u in old:
                stats["unchanged"] += 1; results[u] = old[u]; return
            if r.status_code in (404, 410):
                stats["gone"] += 1; return            # page removed -> drop from index
            if r.status_code != 200 or "html" not in r.headers.get("content-type", "html"):
                stats["failed"] += 1; results[u] = old.get(u)
                k = f"HTTP {r.status_code} {r.headers.get('content-type','')[:30]}"; why[k] = why.get(k, 0) + 1; return
        page = extract(r.text); page.update(url=u, fetched_at=int(time.time()))
        with lock:
            if u in old and old[u].get("hash") == page["hash"]:
                stats["unchanged"] += 1
            else:
                stats["changed" if u in old else "new"] += 1
            state[u] = {"etag": r.headers.get("ETag"), "lm": r.headers.get("Last-Modified")}
            results[u] = page

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, url_list))
    tmp = out.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        for u in url_list:
            if results.get(u):
                f.write(json.dumps(results[u], ensure_ascii=False) + "\n")
    tmp.replace(out)
    state_file.write_text(json.dumps(state))
    if why: print("Failure reasons:", dict(sorted(why.items(), key=lambda x: -x[1])[:5]))
    return stats

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("urls"); ap.add_argument("--out", default=str(config.PAGES_FILE))
    ap.add_argument("--workers", type=int, default=4); ap.add_argument("--delay", type=float, default=0.3)
    ap.add_argument("--allow-host", action="append", default=[])
    a = ap.parse_args()
    config.ALLOWED_HOSTS |= set(a.allow_host)
    lst = U.load_urls(a.urls)
    if a.allow_host and not a.urls.endswith(".csv"):
        lst = [u for u in lst]
    print(f"{len(lst)} URLs", file=sys.stderr)
    print(crawl(lst, a.out, workers=a.workers, delay=a.delay))
