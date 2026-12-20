"""Language detection + Hindi/Hinglish -> English query normalisation, tokenizer, stemmer."""
import re, unicodedata, difflib

DEV = re.compile(r"[ऀ-ॿ]")
TOK = re.compile(r"[ऀ-ॿ]+|[a-z0-9]+")

STOP0 = set("""a an the is are was were be been am do does did of to in on at for from by with and or if as it its this that
these those i me my we our you your he she they them what which who whom how when where why can could should would will shall
may might must not no yes any some about into than then there here also so very just please tell give show want need get
au bank small finance much many long time diya diye diya lagega lagegi lagta lagti milega milegi milta milti hona hoga hogi honi batao bataiye bataye bataen mujhe humein ka ki ke ko se me mein hai hain ho hota hoti hote tha thi the kya kaise kab kahan kaun kyun kyon
mera meri mere apna apne aap aapka aapki hum humara hamara tum ye yeh wo woh is us un in par pe aur ya bhi hi toh to
karna karni karne kare karen kar karo kijiye kijie chahiye chahie raha rahi rahe sakta sakti sakte lena dena de le
है हैं का की के को से में पर और या भी ही तो यह वह क्या मिलता मिलती मिलेगा मिलेगी होता होती लगता लगती लगेगा लिए कौन वाले वाली कैसे कब कहाँ कौन क्यों मेरा मेरी मेरे आप हम कर करना करें चाहिए""".split())

# Hinglish / Hindi term -> English banking term(s) used in the (English) page corpus.
LEX = {
 "lone":"loan","lon":"loan","fixd":"fixed","fxd":"fixed","recuring":"recurring","reccuring":"recurring","senoir":"senior","seniar":"senior",
 "kon":"who","khol":"open","khole":"open","kholta":"open","bhai":"","yaar":"","liye":"","apy":"atal pension yojana","atal":"atal","अटल":"atal","पेंशन":"pension","pension":"pension","योजना":"scheme","umra":"age","umar":"age","उम्र":"age","आयु":"age","age":"age",
 "nri":"nri","interest":"interest","intrest":"interest","intarest":"interest","kids":"kids","बच्चों":"kids",
 "khata":"account","khate":"account","khaata":"account","account":"account","अकाउंट":"account","खाता":"account","खाते":"account",
 "byaj":"interest","byaaj":"interest","vyaj":"interest","ब्याज":"interest","sood":"interest",
 "dar":"rate","daren":"rates","dhar":"rate","दर":"rate","दरें":"rates","rate":"rate",
 "bachat":"savings","बचत":"savings","saving":"savings",
 "jama":"deposit","जमा":"deposit","fd":"fixed deposit","एफडी":"fixed deposit","sawadhi":"fixed deposit","सावधि":"fixed deposit",
 "rd":"recurring deposit","आरडी":"recurring deposit",
 "karz":"loan","karj":"loan","rin":"loan","ऋण":"loan","कर्ज":"loan","लोन":"loan","loan":"loan",
 "grih":"home","ghar":"home","awas":"home","गृह":"home","होम":"home",
 "gaadi":"vehicle","vahan":"vehicle","गाड़ी":"vehicle","वाहन":"vehicle",
 "shulk":"charges","charge":"charges","charges":"charges","fees":"fee","fee":"fee","शुल्क":"charges","फीस":"fee","kharcha":"charges",
 "kholna":"open","kholne":"open","khulwana":"open","खोलना":"open","खोलने":"open","खुलवाना":"open",
 "band":"close","बंद":"close","closure":"close",
 "paatrata":"eligibility","patrta":"eligibility","पात्रता":"eligibility","eligible":"eligibility",
 "dastavez":"documents","dastavej":"documents","documents":"documents","कागज़":"documents","दस्तावेज़":"documents","दस्तावेज":"documents","kagaz":"documents",
 "aavedan":"apply","avedan":"apply","आवेदन":"apply","apply":"apply",
 "shikayat":"complaint","shikayt":"complaint","शिकायत":"complaint",
 "dhokhadhadi":"fraud","dhokha":"fraud","धोखाधड़ी":"fraud","ठगी":"fraud","thagi":"fraud",
 "kho":"lost","gaya":"lost","khoya":"lost","खो":"lost","खोया":"lost","chori":"stolen","चोरी":"stolen",
 "card":"card","कार्ड":"card","क्रेडिट":"credit","credit":"credit","डेबिट":"debit","debit":"debit",
 "sima":"limit","seema":"limit","सीमा":"limit","limit":"limit",
 "nikalna":"withdraw","nikasi":"withdrawal","निकासी":"withdrawal","nikaal":"withdraw",
 "shesh":"balance","balance":"balance","शेष":"balance",
 "shakha":"branch","शाखा":"branch","branch":"branch","nazdiki":"nearest","nearest":"nearest","najdiki":"nearest",
 "grahak":"customer","ग्राहक":"customer","sampark":"contact","संपर्क":"contact","sahayata":"support","सहायता":"support","madad":"help","मदद":"help",
 "samay":"time","kitna":"","kitni":"","kitne":"","कितना":"","कितनी":"",
 "nyunatam":"minimum","minimum":"minimum","न्यूनतम":"minimum","kam se kam":"minimum","adhiktam":"maximum","अधिकतम":"maximum",
 "pratishat":"percent","प्रतिशत":"percent",
 "varsh":"year","saal":"year","sal":"year","वर्ष":"year","साल":"year","mahina":"month","mahine":"month","महीने":"month",
 "vyapar":"business","vyavsay":"business","व्यापार":"business","business":"business",
 "nri":"nri","pravasi":"nri","प्रवासी":"nri",
 "bima":"insurance","बीमा":"insurance",
 "vaapis":"refund","wapas":"refund","वापस":"refund",
 "badalna":"change","badlna":"change","बदलना":"change","navikaran":"renew","renew":"renew",
 "mobile":"mobile","number":"number","नंबर":"number","मोबाइल":"mobile","pin":"pin","पिन":"pin",
 "forex":"forex","videshi":"foreign","विदेशी":"foreign","mudra":"currency","मुद्रा":"currency",
 "wariyar":"senior","varishth":"senior","वरिष्ठ":"senior","nagrik":"citizen","नागरिक":"citizen",
 "upi":"upi","yooepai":"upi","netbanking":"netbanking","app":"app","एप":"app","ऐप":"app",
 "पर्सनल":"personal","गोल्ड":"gold","लॉकर":"locker","फॉरेक्स":"forex","राशि":"amount","लाख":"lakh","करोड़":"crore","तक":"","अधिकतम":"maximum","कितनी":"","पासबुक":"passbook","चेक":"cheque","बुक":"book","गाडी":"vehicle","कार":"car","प्रोसेसिंग":"processing","फॉर्म":"form","kitna":"","lakh":"lakh","crore":"crore","mausam":"weather","kaisa":"","kaisi":"","aaj":"today","ka":"",
 "kya":"","hai":"","kaise":"","tod":"premature withdrawal","todna":"premature withdrawal","todne":"premature withdrawal","pehle":"premature","समय":"","penalty":"penalty","jurmana":"penalty","जुर्माना":"penalty",
}
HINGLISH_MARK = set("""kya kaise kab kahan kaun kyun kyon mera meri mere hai hain nahi nahin chahiye karna karne kare karen
kholna khata byaj dar kitna kitni milega milta lagega lagta shikayat paisa paise wapas jama nikalna band ho sakta
sakte batao bataiye bataye mujhe humein aap apna""".split())

def deva_norm(s):
    s = unicodedata.normalize("NFC", s)
    s = s.replace("़", "").replace("ँ", "ं")   # nukta off, chandrabindu -> anusvara
    s = s.replace("ड़", "ड").replace("ढ़", "ढ")
    return s

def tokens(text):
    return TOK.findall(deva_norm(text.lower()))

def detect(text):
    n_dev = len(DEV.findall(text))
    letters = sum(c.isalpha() for c in text) or 1
    if n_dev / letters > 0.3:
        return "hi"
    toks = [t for t in tokens(text) if t.isalpha()]
    hits = sum(t in HINGLISH_MARK for t in toks)
    if hits >= 2 or (toks and hits / len(toks) >= 0.25):
        return "hinglish"
    return "en"

def stem(w):
    if DEV.match(w) or len(w) <= 3 or w.isdigit():
        return w
    for suf, rep in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            if suf == "s" and w.endswith(("ss", "us", "is")):
                return w
            return w[: -len(suf)] + rep
    return w

def analyze(text):
    """Corpus/query analyzer: tokens -> stopword-filtered stems."""
    return [stem(t) for t in tokens(text) if t not in STOP]

LEX = {deva_norm(k): v for k, v in LEX.items()}
STOP = {deva_norm(w) for w in STOP0}
_vocab_cache = {"id": None, "words": None}

def normalise_query(q, vocab=None):
    """Return (english_query, notes). Expands Hindi/Hinglish terms; fixes typos against corpus vocab."""
    toks = tokens(q)
    out = []
    for t in toks:
        if t in LEX:
            v = LEX[t]
            if v:
                out.extend(v.split())
            continue
        if t in STOP:
            continue
        if vocab is not None and not t.isdigit() and not DEV.match(t) and len(t) >= 4 and stem(t) not in vocab and t not in vocab:
            m = difflib.get_close_matches(stem(t), vocab_words(vocab), n=1, cutoff=0.8)
            if m:
                out.append(m[0]); continue
        out.append(t)
    return " ".join(out)

def vocab_words(vocab):
    if _vocab_cache["id"] != id(vocab):
        _vocab_cache["id"] = id(vocab); _vocab_cache["words"] = list(vocab)
    return _vocab_cache["words"]
