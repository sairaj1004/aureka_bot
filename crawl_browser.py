"""Backup crawler using a real browser (for sites that block plain requests).
Setup once:  pip install playwright   then   python -m playwright install chromium
Run:         python crawl_browser.py live_urls.csv [--limit 50] [--headed]
Resumable: re-run and it skips pages already saved."""
import argparse, json, time, sys, random
from pathlib import Path
from playwright.sync_api import sync_playwright
from aureka import config, urls as U
from aureka.extract import extract

ap = argparse.ArgumentParser()
ap.add_argument("urls"); ap.add_argument("--out", default=str(config.PAGES_FILE))
ap.add_argument("--limit", type=int, default=0); ap.add_argument("--headed", action="store_true")
ap.add_argument("--allow-host", action="append", default=[])
a = ap.parse_args()
config.ALLOWED_HOSTS |= set(a.allow_host)
lst = U.load_urls(a.urls)
if a.limit: lst = lst[:a.limit]
out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
done = set()
if out.exists():
    for l in open(out, encoding="utf-8"):
        if l.strip(): done.add(json.loads(l)["url"])
todo = [u for u in lst if u not in done]
print(f"{len(done)} already saved, {len(todo)} to fetch", file=sys.stderr)
ok = bad = 0
with sync_playwright() as p, open(out, "a", encoding="utf-8") as f:
    br = p.chromium.launch(headless=not a.headed)
    ctx = br.new_context(locale="en-IN", viewport={"width": 1366, "height": 900})
    page = ctx.new_page()
    for i, u in enumerate(todo, 1):
        try:
            r = page.goto(u, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(1200)
            if r is None or r.status != 200:
                bad += 1; print("skip", r.status if r else None, u, file=sys.stderr); continue
            pg = extract(page.content()); pg.update(url=u, fetched_at=int(time.time()))
            if pg["blocks"]:
                f.write(json.dumps(pg, ensure_ascii=False) + "\n"); f.flush(); ok += 1
            else:
                bad += 1
        except Exception as e:
            bad += 1; print("error", u, str(e)[:100], file=sys.stderr)
        if i % 25 == 0: print(f"{i}/{len(todo)} ok={ok} bad={bad}", file=sys.stderr)
        time.sleep(random.uniform(0.4, 1.0))
    br.close()
print({"saved": ok, "failed": bad})
