# AUreka Bot: grounded multilingual AI search assistant for au.bank.in (Theme 1, PS-01)

Answers customer questions in English, Hindi and Hinglish using only AU Bank's public website pages, with a source link on every answer.
Refuses instead of guessing. Routes account, fraud and human-help requests to official channels. Never collects OTP/PIN/CVV/card data and never performs transactions.

## Quick start (offline mode, no model, no cloud)
```
pip install -r requirements.txt
# put the crawled pages in data/pages.jsonl (or crawl: python crawl.py live_urls.csv --workers 2 --delay 1.0)
python build_index.py
python -m pytest -q tests
python app.py                      # http://localhost:8000  (use gunicorn -w 2 -b 0.0.0.0:8000 app:app in production)
```
Embed on any page: `<script src="http://HOST:8000/widget.js" data-api="http://HOST:8000" defer></script>`

## Optional language model (disclosed third party)
`AUREKA_LLM=openai` with `OPENAI_API_KEY` or `AUREKA_OPENAI_SECRET_ID` (AWS Secrets Manager), `AUREKA_OPENAI_MODEL`, optional `AUREKA_OPENAI_URL`
(any OpenAI-compatible API, e.g. Gemini). Answers are verified against the retrieved passages and fall back to extractive answers.

## Key environment variables
AUREKA_LLM, AUREKA_ADMIN_TOKEN, AUREKA_AUTO_REFRESH, AUREKA_URLS, AUREKA_RATE (requests per minute per IP), AUREKA_COVERAGE_MIN, AWS_REGION.

## Evaluate
```
AUREKA_LLM=none python eval/run_eval.py eval/questions_130.jsonl --out results.json
AUREKA_LLM=none python eval/run_eval.py eval/questions_heldout2.jsonl --out heldout2.json
python eval/adversarial_tests.py --md adversarial_results.md
locust -f loadtest/locustfile.py --host http://SERVER:8000 --users 20 --spawn-rate 2 --run-time 2m --headless --csv loadtest/result   # own server only
```
`eval/human_eval_sheet.csv` is the sheet for the human evaluation (two raters).

## Layout
aureka/ (extract, chunk, lang, retrieve, guard, answer, service), crawl.py, build_index.py, app.py, widget.js, eval/, loadtest/, tests/, DEPLOY_AWS.md, HANDOFF.md.

## Guardrails
Only authorised public au.bank.in content. Polite crawling (few workers, delay, conditional requests). Load tests only against our own server. Keys are never stored in code or logs.
See the Submission Document for architecture, threat model, results and limitations.
