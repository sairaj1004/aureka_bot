"""HTML -> title + ordered text blocks, with boilerplate stripped."""
import re, hashlib
from collections import Counter
from bs4 import BeautifulSoup

DROP_TAGS = ["script", "style", "noscript", "svg", "iframe", "form", "button", "select", "template", "head"]
DROP_HINT = re.compile(r"(^|[-_ ])(nav|navbar|menu|footer|header|breadcrumb|cookie|modal|popup|language|lang-select|social|sidebar|search|login)([-_ ]|$)", re.I)
WS = re.compile(r"\s+")

def norm(t):
    return WS.sub(" ", t.replace("\xa0", " ")).strip()

def extract(html):
    soup = BeautifulSoup(html, "lxml")
    title = norm(soup.title.get_text()) if soup.title else ""
    for t in soup(DROP_TAGS):
        t.decompose()
    for t in soup(["nav", "footer", "header", "aside"]):
        t.decompose()
    for t in soup.find_all(True):
        if t.attrs is None:
            continue
        cls = " ".join(t.get("class", []) or []) + " " + (t.get("id") or "")
        if cls.strip() and DROP_HINT.search(cls) and t.name not in ("html", "body", "main", "article"):
            t.decompose()
    root = soup.find("main") or soup.find("article") or soup.body or soup
    blocks, seen = [], set()
    # tables first: one block per row, header-prefixed so numbers stay with their labels
    for tb in root.find_all("table"):
        rows = [[norm(c.get_text(" ")) for c in tr.find_all(["th", "td"])] for tr in tb.find_all("tr")]
        rows = [[c for c in r] for r in rows if any(r)]
        if not rows: continue
        head = rows[0]
        hdr_ok = len(rows) > 1 and all(head) and len(set(head)) == len(head)
        out = []
        for r in (rows[1:] if hdr_ok else rows):
            if hdr_ok and len(r) == len(head):
                out.append("; ".join(f"{h}: {c}" for h, c in zip(head, r) if c))
            else:
                out.append(" | ".join(c for c in r if c))
        tb.attrs["_rows"] = out
    for el in root.find_all(["h1", "h2", "h3", "h4", "p", "li", "td", "th", "dt", "dd", "table"]):
        if el.name == "table":
            for row in el.attrs.get("_rows", []):
                if row.strip(): blocks.append(["p", row])
            continue
        if el.find_parent("table") is not None:
            continue
        if el.name in ("li", "dd") and el.find(["p", "li"]):
            continue
        txt = norm(el.get_text(" "))
        if len(txt) < 3:
            continue
        if len(txt) >= 25:
            if txt in seen: continue
            seen.add(txt)
        blocks.append(["h" if el.name[0] == "h" and len(el.name) == 2 else "p", txt])
    h1 = next((b[1] for b in blocks if b[0] == "h"), "")
    if not title or len(title) < 4:
        title = h1
    title = re.sub(r"\s*[|\-–]\s*AU Small Finance Bank.*$", "", title, flags=re.I)
    return {"title": title, "blocks": blocks, "hash": hashlib.sha1(html.encode("utf-8", "ignore")).hexdigest()}

def strip_boilerplate(pages, min_pages=10, frac=0.08):
    """Drop blocks that repeat across many pages (menus, footers rendered as plain text)."""
    n = len(pages)
    if n < min_pages:
        return pages
    df = Counter()
    for p in pages:
        for t in {b[1].lower() for b in p["blocks"]}:
            df[t] += 1
    limit = max(4, int(frac * n))
    for p in pages:
        p["blocks"] = [b for b in p["blocks"] if df[b[1].lower()] <= limit]
    return pages
