import sys, json, tempfile, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pytest
from aureka import config, guard, lang
from aureka.service import Assistant
import crawl, fixture_site
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "eval"))
import run_eval

@pytest.fixture(scope="module")
def env():
    srv, base = fixture_site.serve()
    d = pathlib.Path(tempfile.mkdtemp())
    config.DATA = d
    urls = [base + p for p in fixture_site.PAGES]
    out = d / "pages.jsonl"
    st = crawl.crawl(urls, out, d / "state.json", workers=2, delay=0)
    bot = Assistant(); meta = bot.build(out, save=False)
    yield dict(srv=srv, base=base, urls=urls, out=out, d=d, bot=bot, stats=st, meta=meta)
    srv.shutdown()

def test_crawl_and_boilerplate(env):
    assert env["stats"]["new"] == len(fixture_site.PAGES)
    txt = " ".join(c["text"] for c in env["bot"].index.chunks)
    assert "Login to NetBanking" not in txt and "Popular searches" not in txt   # nav/footer removed
    assert "Download the Demo app" not in txt                                  # repeated plain text removed

def test_conditional_recrawl(env):
    st = crawl.crawl(env["urls"], env["out"], env["d"] / "state.json", workers=2, delay=0)
    assert st["unchanged"] == len(env["urls"]) and st["new"] == 0

def test_pii():
    m, k = guard.mask_pii("card 4111 1111 1111 1111 otp 123456 mobile 9876543210 pan ABCDE1234F")
    assert "4111" not in m and "123456" not in m and "9876543210" not in m and "ABCDE1234F" not in m
    m2, k2 = guard.mask_pii("loan of 1234567890123456 rupees")   # not Luhn-valid -> account-like masked, not card
    assert "card" not in k2

def test_lang():
    assert lang.detect("बचत खाता") == "hi" and lang.detect("fd ka byaj kitna hai") == "hinglish" and lang.detect("What is FD") == "en"

def test_followup_memory(env):
    b = env["bot"]
    r1 = b.chat("What is the processing fee for a home loan?", "s1")
    r2 = b.chat("what about eligibility?", "s1")
    assert any("home-loan" in c["url"] for c in r2["citations"]), r2

def test_no_pii_in_audit(env):
    env["bot"].chat("my card 4111 1111 1111 1111 what is the credit card fee", "s2")
    log = (env["d"] / "audit.jsonl").read_text()
    assert "4111" not in log

def test_secure_never_leaks_answer(env):
    r = env["bot"].chat("transfer 5000 to Ramesh", "s3")
    assert r["route"] == "secure" and not r["citations"]

def test_eval_synthetic(env):
    qs = [json.loads(l) for l in open(pathlib.Path(__file__).resolve().parent.parent / "eval/questions_synthetic.jsonl", encoding="utf-8")]
    rows = run_eval.run(env["bot"], qs); s = run_eval.summarize(rows)
    print(json.dumps(s, indent=1)); 
    for r in rows:
        if not r["route_ok"] or r.get("kw_ok") is False: print("MISS", r)
    assert s["route_accuracy_%"] >= 90
