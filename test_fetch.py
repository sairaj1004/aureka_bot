import requests
for u in ["https://www.au.bank.in/", "https://www.au.bank.in/personal-banking/savings-account/savings-account-value"]:
    try:
        r = requests.get(u, timeout=20, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0 Safari/537.36"})
        print(u, r.status_code, r.headers.get("content-type"), len(r.text))
    except Exception as e:
        print(u, "ERROR", type(e).__name__, str(e)[:300])
