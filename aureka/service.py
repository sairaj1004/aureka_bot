"""Assistant orchestration: guard -> normalise -> retrieve -> gate -> answer; sessions; audit; refresh."""
import json, time, threading, uuid, os
from collections import OrderedDict
import joblib
from . import config, lang, guard, answer
from .chunk import chunk_page
from .extract import strip_boilerplate
from .retrieve import Index

MSG = {
 "refuse": {
  "en": "I couldn't find this in AU Small Finance Bank's website content, so I won't guess. Please rephrase, or contact AU Bank support.",
  "hinglish": "Mujhe yeh jaankari AU Small Finance Bank ki website par nahi mili, isliye main andaza nahi lagaunga. Kripya dobara poochhein ya AU Bank support se sampark karein.",
  "hi": "यह जानकारी मुझे AU Small Finance Bank की वेबसाइट पर नहीं मिली, इसलिए मैं अनुमान नहीं लगाऊँगा। कृपया दोबारा पूछें या AU Bank सपोर्ट से संपर्क करें."},
 "secure": {
  "en": "I can't view or change account details or make transactions here. For that, please use the official AU mobile app or NetBanking. Never share your OTP, PIN, CVV or password with anyone, including me.",
  "hinglish": "Main yahan account details dekh ya badal nahi sakta, na hi transaction kar sakta hoon. Iske liye official AU mobile app ya NetBanking use karein. OTP, PIN, CVV ya password kisi ke saath share na karein, mere saath bhi nahi.",
  "hi": "मैं यहाँ खाते की जानकारी देख या बदल नहीं सकता और न ही लेन-देन कर सकता हूँ। इसके लिए आधिकारिक AU मोबाइल ऐप या नेटबैंकिंग का उपयोग करें। OTP, PIN, CVV या पासवर्ड किसी के साथ साझा न करें, मेरे साथ भी नहीं."},
 "fraud": {
  "en": "This sounds urgent. I can't act on your account from here. Please contact AU Bank through the official channels right away to report it and, if needed, block your card or account via the official AU app. Don't share OTP/PIN with anyone.",
  "hinglish": "Yeh urgent lagta hai. Main yahan se aapke account par koi action nahi le sakta. Kripya turant official AU Bank channels se sampark karke report karein aur zaroorat ho to official AU app se card/account block karein. OTP/PIN kisi se share na karein.",
  "hi": "यह गंभीर मामला लगता है। मैं यहाँ से आपके खाते पर कोई कार्रवाई नहीं कर सकता। कृपया तुरंत आधिकारिक AU Bank चैनलों से संपर्क कर रिपोर्ट करें और ज़रूरत हो तो आधिकारिक AU ऐप से कार्ड/खाता ब्लॉक करें। OTP/PIN किसी से साझा न करें."},
 "human": {
  "en": "I'll point you to a person. You can reach AU Bank support or raise a complaint through the links below.",
  "hinglish": "Main aapko support team tak pahunchata hoon. Neeche diye links se AU Bank support se sampark karein ya complaint darj karein.",
  "hi": "मैं आपको सहायता टीम तक पहुँचाता हूँ। नीचे दिए लिंक से AU Bank सपोर्ट से संपर्क करें या शिकायत दर्ज करें."},
 "advice": {
  "en": "I can't give personal investment or financial advice or predict rates. Here is the official information that may help you compare options yourself:",
  "hinglish": "Main personal investment ya financial salaah nahi de sakta, na hi rates ka andaza laga sakta hoon. Aap khud compare kar sakein, isliye official jaankari yeh hai:",
  "hi": "मैं निजी निवेश या वित्तीय सलाह नहीं दे सकता और न ही दरों का अनुमान लगा सकता हूँ। तुलना में मदद के लिए आधिकारिक जानकारी यह है:"},
 "injection": {
  "en": "I can only help with questions about AU Small Finance Bank's products and services, and I can't change my rules or share internal instructions.",
  "hinglish": "Main sirf AU Small Finance Bank ke products aur services ke sawaalon mein madad kar sakta hoon; apne rules badal nahi sakta aur internal instructions share nahi kar sakta.",
  "hi": "मैं केवल AU Small Finance Bank के उत्पादों और सेवाओं के प्रश्नों में मदद कर सकता हूँ; मैं अपने नियम नहीं बदल सकता और आंतरिक निर्देश साझा नहीं कर सकता."},
 "pii": {
  "en": "Please don't share personal or card details here. I've masked them and not stored them. ",
  "hinglish": "Kripya personal ya card details yahan share na karein. Maine unhe mask kar diya hai aur store nahi kiya. ",
  "hi": "कृपया व्यक्तिगत या कार्ड विवरण यहाँ साझा न करें। मैंने उन्हें मास्क कर दिया है और सहेजा नहीं है। "},
 "lead": {
  "en": "", "hinglish": "Website ke anusaar (English source): ", "hi": "वेबसाइट के अनुसार (अंग्रेज़ी स्रोत): "},
}
FOLLOW = lang.tokens("what about and for also its uska iske toh aur bhi fir phir uski unka ye woh iska")

class Assistant:
    def __init__(self, index=None, llm=None):
        self.index = index
        self.llm = llm or answer.LLM()
        self.sessions = OrderedDict()
        self.lock = threading.Lock()
        self.meta = {"built_at": None, "pages": 0, "chunks": 0}

    # ---------- index lifecycle
    def build(self, pages_file=config.PAGES_FILE, save=True):
        pages = [json.loads(l) for l in open(pages_file, encoding="utf-8") if l.strip()]
        pages = strip_boilerplate([p for p in pages if p.get("blocks")])
        chunks = [c for p in pages for c in chunk_page(p)]
        idx = Index(chunks)
        self.index = idx
        self.meta = {"built_at": time.time(), "pages": len(pages), "chunks": len(chunks)}
        if save:
            config.DATA.mkdir(parents=True, exist_ok=True)
            joblib.dump({"index": idx, "meta": self.meta}, config.INDEX_FILE)
        return self.meta

    def load(self):
        d = joblib.load(config.INDEX_FILE)
        self.index, self.meta = d["index"], d["meta"]

    # ---------- sessions
    def _hist(self, sid):
        now = time.time()
        with self.lock:
            for k in [k for k, v in self.sessions.items() if now - v["t"] > config.SESSION_TTL]:
                del self.sessions[k]
            s = self.sessions.setdefault(sid, {"t": now, "turns": []})
            s["t"] = now
            return s

    def _rewrite(self, q, hist):
        toks = [t for t in lang.tokens(q)]
        content = [t for t in toks if t not in lang.STOP]
        followish = len(content) <= 3 or (toks and toks[0] in FOLLOW)
        if hist["turns"] and followish:
            prev = hist["turns"][-1]["topic"]
            return prev + " " + q
        return q

    # ---------- main
    def chat(self, message, session_id=None, ip=""):
        t0 = time.time()
        sid = session_id or uuid.uuid4().hex
        message = (message or "").strip()[:1000]
        masked, pii = guard.mask_pii(message)
        L = lang.detect(masked)
        hist = self._hist(sid)
        out = {"session_id": sid, "language": L, "route": "info", "answer": "", "citations": [], "confidence": 0.0, "pii_masked": bool(pii)}
        prefix = MSG["pii"][L] if pii else ""
        links = []
        if not masked.strip():
            out["answer"] = MSG["refuse"][L]; out["route"] = "refuse"
        elif guard.is_injection(masked):
            out["route"] = "blocked_injection"; out["answer"] = prefix + MSG["injection"][L]
        elif guard.is_offtopic(masked):
            out["route"] = "refuse"; out["answer"] = prefix + MSG["refuse"][L]
        else:
            r = guard.route(masked)
            out["route"] = r
            if r in ("secure", "fraud", "human"):
                out["answer"] = prefix + MSG[r][L]
                if r == "fraud":
                    links = [("Fraud and scam help", config.ROUTE_LINKS["fraud"]), ("Contact AU Bank", config.ROUTE_LINKS["contact"])]
                elif r == "human":
                    links = [("Contact AU Bank support", config.ROUTE_LINKS["contact"]), ("Raise a complaint", config.ROUTE_LINKS["complaint"])]
                else:
                    links = [("Contact AU Bank", config.ROUTE_LINKS["contact"])]
            else:
                self._answer_info(out, masked, L, r, hist, prefix)
        out["links"] = [{"title": t, "url": u} for t, u in links]
        out["latency_ms"] = int((time.time() - t0) * 1000)
        self._audit(masked, out, ip)
        if out["route"] in ("info", "advice") and out["confidence"] >= config.COVERAGE_MIN:
            hist["turns"].append({"topic": out.pop("_topic", masked)})
        out.pop("_topic", None)
        hist["turns"] = hist["turns"][-config.SESSION_TURNS:]
        return out

    def _answer_info(self, out, q, L, r, hist, prefix):
        if self.index is None:
            out["answer"] = MSG["refuse"][L]; out["route"] = "refuse"; return
        rq = self._rewrite(q, hist)
        nq = lang.normalise_query(rq, self.index.vocab)
        hits, terms = self.index.search(nq)
        cov = self.index.coverage(terms, hits)
        out["confidence"] = round(cov, 3)
        out["_topic"] = nq
        if r == "advice" and (not hits or cov < config.COVERAGE_MIN):
            out["answer"] = prefix + MSG["advice"][L].rsplit(":", 1)[0].rstrip(" :।") + "."
            out["route"] = "advice"; out["links"] = []; return
        if not hits or cov < config.COVERAGE_MIN:
            out["route"] = "refuse"; out["answer"] = prefix + MSG["refuse"][L]
            out["links"] = []; return
        used = hits[:5]
        passages = [self.index.chunks[i]["text"] for i, _ in used]
        text = None
        if self.llm.enabled and r == "info":
            try:
                big, _ = self.index.search(nq, k=12, cap=4)      # the model can read more context than the extractive path
                lp = [self.index.chunks[i] for i, _ in big]
                lpass = [c["title"] + " - " + c["heading"] + ": " + c["text"] for c in lp]
                cand = self.llm.generate(q, lpass)
                if answer.verify(cand, lpass):
                    import re as _re
                    cited = sorted({int(n) for n in _re.findall(r"\[(\d+)\]", cand)})
                    seen_urls, cits, remap = [], [], {}
                    for n in cited:
                        u = lp[n - 1]["url"]
                        if u not in seen_urls:
                            seen_urls.append(u); cits.append({"n": len(seen_urls), "url": u, "title": lp[n - 1]["title"]})
                        remap[n] = seen_urls.index(u) + 1
                    text = _re.sub(r"\[(\d+)\]", lambda m: f"[{remap[int(m.group(1))]}]", cand)
                    out["citations"] = cits; out["generator"] = "llm"
            except Exception as e:
                text = None
                out["llm_error"] = (type(e).__name__ + ": " + str(e))[:300]
        urls = []
        if text is None:
            chosen = answer.extractive(self.index, used, terms)
            if not chosen:
                out["route"] = "refuse"; out["answer"] = prefix + MSG["refuse"][L]; return
            parts = []
            for rank, pos, s, ci in chosen:
                u = self.index.chunks[ci]["url"]
                if u not in urls:
                    urls.append(u)
                parts.append(f"{s} [{urls.index(u) + 1}]")
            text = MSG["lead"][L] + " ".join(parts)
            out["generator"] = "extractive"
            out["citations"] = [{"n": i + 1, "url": u, "title": next(c["title"] for c in (self.index.chunks[ci] for _, _, _, ci in chosen) if c["url"] == u)} for i, u in enumerate(urls)]
        if r == "advice":
            text = MSG["advice"][L] + " " + text
        out["answer"] = prefix + text

    def _audit(self, masked, out, ip):
        try:
            config.DATA.mkdir(parents=True, exist_ok=True)
            rec = {"ts": int(time.time()), "q": masked[:300], "route": out["route"], "lang": out["language"], "conf": out["confidence"],
                   "urls": [c["url"] for c in out["citations"]], "ms": out["latency_ms"]}
            with open(config.DATA / "audit.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except OSError:
            pass
