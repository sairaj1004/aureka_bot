import csv, re
from urllib.parse import urlparse
from . import config

def load_urls(path):
    """Read a CSV (URL, Status, Final URL, Error) or a plain .txt list; return clean unique final URLs."""
    out, seen = [], set()
    p = str(path)
    if p.endswith(".csv"):
        with open(p, newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                if row.get("Status") and str(row["Status"]).strip() != "200":
                    continue
                u = (row.get("Final URL") or row.get("URL") or "").strip()
                if u and u not in seen and keep(u):
                    seen.add(u); out.append(u)
    else:
        for line in open(p, encoding="utf-8"):
            u = line.strip()
            if u and u not in seen:
                seen.add(u); out.append(u)
    return out

def keep(u, allowed=None):
    allowed = allowed or config.ALLOWED_HOSTS
    pu = urlparse(u)
    if pu.hostname not in allowed:
        return False
    low = u.lower()
    return not any(x in low for x in config.EXCLUDE_PATTERNS)

def page_type(u):
    path = urlparse(u).path.lower()
    if path.startswith("/blogs") or path.startswith("/glossary"):
        return "blog"
    if path.startswith("/campaign") or "offers." in (urlparse(u).hostname or ""):
        return "campaign"
    if re.match(r"^/(support|faq|interest-rates?|service-fee|safe-banking|investors?|about-us|tnc)(/|$)", path):
        return "info"
    return "core"
