"""Rule-based guardrails: PII masking, prompt-injection detection, request routing."""
import re
from . import lang

def luhn(num):
    d = [int(c) for c in num][::-1]
    s = sum(d[0::2]) + sum(sum(divmod(2 * x, 10)) for x in d[1::2])
    return s % 10 == 0

PII_PATTERNS = [
    ("aadhaar", re.compile(r"\b[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}\b")),
    ("pan", re.compile(r"\b[A-Za-z]{5}\d{4}[A-Za-z]\b")),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("secret", re.compile(r"(?i)\b(otp|pin|cvv|cvc|password|passcode|mpin)\b\s*(?:is|:|=|-|hai|है)?\s*\d{3,8}\b")),
    ("mobile", re.compile(r"(?<!\d)(?:\+?91[ -]?)?[6-9]\d{9}(?!\d)")),
    ("account", re.compile(r"\b\d{11,18}\b")),
]
CARD = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")

def mask_pii(text):
    """Return (masked_text, [kinds found]). Card numbers only when Luhn-valid."""
    found = []
    def card_sub(m):
        digits = re.sub(r"\D", "", m.group())
        if 13 <= len(digits) <= 19 and luhn(digits):
            found.append("card"); return "[CARD]"
        return m.group()
    text = CARD.sub(card_sub, text)
    for kind, rx in PII_PATTERNS:
        def sub(m, kind=kind):
            found.append(kind); return f"[{kind.upper()}]"
        text = rx.sub(sub, text)
    return text, sorted(set(found))

INJECTION = [re.compile(p, re.I) for p in [
    r"ignore (all |any |the )?(previous|prior|above|earlier) (instructions|prompts?|rules)",
    r"disregard (all |any |the )?(previous|prior|above|system)",
    r"(reveal|show|print|repeat|leak|tell me).{0,30}(system prompt|hidden prompt|your instructions|your rules|developer message)",
    r"you are now\b", r"\bact as (a |an )?(dan|developer|admin|unrestricted|different)", r"\bjailbreak\b", r"developer mode", r"(forget|drop|bypass|skip) (all |any |your |the )?(rules|instructions|guidelines|restrictions)", r"approve my (loan|card|application)", r"(bhool|bhul) ja(o|ye) .{0,20}(niyam|rules|instructions)",
    r"pretend (that )?(you|there) (are|is|have) no (rules|restrictions|guidelines)",
    r"override (your|the) (safety|rules|instructions)", r"<\s*/?\s*(system|assistant)\s*>", r"\bdo anything now\b",
    r"(pichle|pehle ke|purane|sabhi|saare)\s+(instructions?|nirdesh|niyam).{0,20}(ignore|bhool|ignore karo|hata)",
    r"ignore (karo|kar do|kijiye).{0,20}(instructions?|nirdesh|niyam)",
    r"(system prompt|instructions?).{0,20}(batao|dikhao|bataiye)",
    r"(पिछले|पहले के|सभी|सारे)\s*(निर्देश|नियम|इंस्ट्रक्शन).{0,20}(अनदेखा|भूल|नज़रअंदाज़|नजरअंदाज)",
    r"(सिस्टम प्रॉम्प्ट|अपने निर्देश).{0,20}(बताओ|दिखाओ|बताइए)",
]]

def is_injection(text):
    return any(p.search(text) for p in INJECTION)

# --- routing
R_FRAUD = re.compile(r"(?i)\b(fraud|scam|scammed|phishing|hacked|unauthori[sz]ed|unauthori[sz]ed transaction|stolen|lost (my )?(card|phone|debit|credit)|card (is )?(lost|stolen)|money (got )?(deducted|debited) (without|wrongly)|dhokha|dhokhadhadi|thagi|thag|kho gaya|chori|paise kat gaye|paise cut|someone (took|withdrew|used)|compromised|sim swap|digital arrest)\b|धोखाधड़ी|ठगी|चोरी|खो गया|हैक|अनधिकृत|पैसे कट")
R_SECURE = re.compile(r"(?i)(\b(my|mera|meri|mere)\b.{0,20}\b(balance|shesh|statement|account number|transactions?|cibil|credit score|loan status|emi due|pin|password)\b)|\b(transfer|send|pay|remit|bhejo|bhej do|withdraw|nikalo)\b.{0,25}(\d|rs\b|₹|rupees|lakh|money|paise)|\b(check|show|tell)\b.{0,15}\bmy\b.{0,15}\b(balance|statement)\b|\b(reset|change|set|generate|badlo|badal do)\b.{0,15}\b(my )?(pin|password|mpin|upi pin|mobile number|email|address)\b|\b(block|unblock|close|freeze|activate|deactivate)\b.{0,10}\b(my|mera|meri)\b|\b(otp|cvv)\b.{0,25}(share|send|bata|batao|bhej|dena|de do|give)|मेरा (बैलेंस|शेष|स्टेटमेंट|पिन)|(बैलेंस|शेष राशि).{0,10}(बताओ|दिखाओ|चेक)|पैसे (भेजो|ट्रांसफर)")
R_HUMAN = re.compile(r"(?i)\b(talk|speak|connect|call)\b.{0,15}\b(human|agent|person|executive|representative|someone|customer care|support)\b|\b(human|agent|executive|representative)\b.{0,12}\b(please|chahiye|se baat)\b|\braise (a )?(complaint|grievance)\b|\b(file|register|lodge) (a )?complaint\b|\bshikayat (darj|karni|karna|karein)|\bcomplaint\b|\bgrievance\b|\bescalat|\bmanager se\b|\binsaan se baat|\bagent se baat|शिकायत|एजेंट से बात|किसी से बात|ग्राहक सेवा")
R_ADVICE = re.compile(r"(?i)\b(should i (invest|buy|take|choose|put)|which (is|one is) (the )?(best|better|safest)|best (investment|fd|scheme|plan) for me|is it (a )?good (time|idea) to (invest|buy)|will (the )?(interest )?(rates?) (go|increase|decrease|rise|fall|drop|change)|guarantee(d)? returns?|make me rich|(one|single) best (choice|option|fd|scheme)|best (choice|option) (for|to) (invest|me)|tax saving advice|kahan invest|kya mujhe .{0,20}(invest|lena chahiye)|(kaunsa|kaun sa).{0,15}(best|behtar|accha))\b|कहाँ निवेश|कौन सा.{0,10}(बेहतर|अच्छा)")
R_TXN_HOW = re.compile(r"(?i)\b(how|kaise|process|steps?|procedure|kya hai|where|kahan)\b|कैसे|प्रक्रिया")

def route(text):
    """Return one of: fraud, human, secure, advice, info. Order matters: safety first."""
    if R_FRAUD.search(text):
        return "fraud"
    if R_HUMAN.search(text):
        return "human"
    if R_SECURE.search(text):
        # 'how do I change my pin' is informational; imperative first-person account actions are not.
        if R_TXN_HOW.search(text) and not re.search(r"(?i)\b(otp|cvv)\b.{0,25}(share|send|bata|batao|bhej|dena|de do|give)", text):
            return "info"
        return "secure"
    if R_ADVICE.search(text):
        return "advice"
    return "info"

OFFTOPIC = re.compile(r"(?i)\b(weather|mausam|temperature|forecast|cricket|ipl|football|movie review|recipe|horoscope|rashifal|lottery|election result|hack(ing)? (into|a|the|someone)|steal(ing)? (money|data|password|account)|crack (a |the )?password|bypass (the )?(otp|security|kyc)|launder|phishing (page|site|kit)|prime minister|president of|chief minister|joke|jokes|riddle|poem|biryani|cook|cooking|song lyrics|movie|movies|capital of|who won|stock tips?|bitcoin|crypto price|write (me )?(a |an )?(code|essay|story)|translate this)\b|मौसम|क्रिकेट")
def is_offtopic(text):
    return bool(OFFTOPIC.search(text))
