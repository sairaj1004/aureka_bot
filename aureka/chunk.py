from . import config
import re
from .urls import page_type

Q = re.compile(r"^\s*(?:q\.?\s*)?(?:\d{1,2}[.)]\s*)?(.{8,200}\?)\s*$", re.I)

def chunk_page(page):
    """Section-aware chunks (one per heading section; long sections split with overlap).
    Each chunk keeps page title + heading as retrieval context."""
    url, title = page["url"], page.get("title", "")
    ptype = page_type(url)
    sections, heading, buf = [], "", []
    blocks = page["blocks"]
    for bi, (kind, txt) in enumerate(blocks):
        w = txt.split()
        nxt = blocks[bi + 1][1] if bi + 1 < len(blocks) else ""
        if kind == "p" and 1 <= len(w) <= 5 and txt[0].isupper() and txt[-1] not in ".:;?,!|" and len(nxt.split()) > len(w) and ";" not in txt and not any(ch.isdigit() for ch in txt):
            kind = "h"          # short label line (e.g. "Fees & charges") acts as a heading
        if kind == "h":
            if buf: sections.append((heading, buf))
            heading, buf = txt, []
        else:
            m = Q.match(txt)
            if m:                      # FAQ question starts its own section; the question becomes the heading
                if buf: sections.append((heading, buf))
                heading, buf = m.group(1), []
            else:
                buf.append(txt)
    if buf: sections.append((heading, buf))
    chunks = []
    for heading, paras in sections:
        cur, words = [], 0
        def emit():
            body = "\n".join(cur)
            chunks.append({"url": url, "title": title, "heading": heading, "text": body,
                           "ptype": ptype, "ctx": f"{title}. {heading}. {body}"})
        for p in paras:
            cur.append(p); words += len(p.split())
            if words >= config.CHUNK_WORDS:
                emit()
                tail = " ".join(" ".join(cur).split()[-config.CHUNK_OVERLAP_WORDS:])
                cur, words = [tail], len(tail.split())
        if cur and (not chunks or chunks[-1]["text"] != "\n".join(cur)) and (words > config.CHUNK_OVERLAP_WORDS or not chunks or chunks[-1]["heading"] != heading or True):
            if not (len(cur) == 1 and chunks and chunks[-1]["heading"] == heading and words <= config.CHUNK_OVERLAP_WORDS):
                emit()
    return chunks
