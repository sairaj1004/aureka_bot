"""Central settings. Everything tunable lives here or in env vars."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("AUREKA_DATA", ROOT / "data"))
PAGES_FILE = DATA / "pages.jsonl"
INDEX_FILE = DATA / "index.joblib"
STATE_FILE = DATA / "crawl_state.json"
AUDIT_FILE = DATA / "audit.jsonl"

# Retrieval
TOP_K = 8
CAND_K = 30
RRF_K = 60
MAX_CHUNKS_PER_URL = 2
CHUNK_WORDS = 70
CHUNK_OVERLAP_WORDS = 12
# Below this idf-weighted query coverage the bot refuses instead of guessing.
COVERAGE_MIN = float(os.environ.get("AUREKA_COVERAGE_MIN", "0.5"))

PAGE_PRIOR = {"core": 1.0, "info": 0.95, "blog": 0.6, "campaign": 0.7}

# Only URLs that exist in the provided live_urls.csv may be linked for routing.
ROUTE_LINKS = {
    "contact": "https://www.au.bank.in/support/contact-us",
    "complaint": "https://www.au.bank.in/support/contact-us/raise-complaint",
    "fraud": "https://www.au.bank.in/safe-banking/fraud-and-scam",
    "investor_grievance": "https://www.au.bank.in/investor-grievance",
}

EXCLUDE_PATTERNS = ["/404", "checksum", "digibot.au.bank.in", "uat", ".pdf"]
ALLOWED_HOSTS = {"www.au.bank.in", "sr.au.bank.in", "offers.au.bank.in"}

SESSION_TTL = 1800
SESSION_TURNS = 6
RATE_LIMIT_PER_MIN = int(os.environ.get("AUREKA_RATE", "30"))
ADMIN_TOKEN = os.environ.get("AUREKA_ADMIN_TOKEN", "")
REFRESH_HOURS = 24
