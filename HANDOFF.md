# HANDOFF: instructions for an AI coding tool (Cursor, Claude Code, Copilot, etc.)

## Context
Hackathon: AUreka by AU Small Finance Bank (HackerEarth), Problem PS-01 "AI-Powered Conversational Search Assistant".
Goal: a grounded chat assistant answering ONLY from au.bank.in public pages (list in live_urls.csv), in English, Hindi and Hinglish, with citations, and refusing instead of guessing.
Judging weights: answer quality/grounding/citations 30%, CX/accessibility/innovation 20%, security/privacy/responsible AI 15%, scalability/cloud 15%, integration ease 10%, evaluation rigor 5%, cost/maintainability 5%. Hidden adversarial questions are likely.

## Constraints (do not break)
- NO AWS dependency. Default is `AUREKA_LLM=none` (fully offline, extractive). Optional: `AUREKA_LLM=openai` with any OpenAI-compatible endpoint (Gemini free tier works). Disclose any third-party model.
- No training is needed: this is retrieval, not a trained model.
- Never collect or store OTP, PIN, CVV, card numbers, Aadhaar, PAN. No transactions.
- Be polite to the bank's site: crawl only when needed, `--workers 2 --delay 1.0`. Never load-test au.bank.in; load-test only our own server. Testing must not burden bank production.
- Never put API keys in files or chat.
- Report only held-out benchmark numbers; do not tune on the held-out split without writing new held-out questions.

## Setup (Windows PowerShell)
```
pip install -r requirements.txt        # if missing: flask scipy scikit-learn joblib numpy requests
python build_index.py                  # needs data/pages.jsonl (user has it; not in zip)
python -m pytest -q tests
$env:AUREKA_LLM="none"; python eval/run_eval.py eval/questions_130.jsonl --out results.json
python app.py                          # API on localhost
```
Layout: aureka/{extract,chunk,lang,retrieve,guard,answer,service}.py, crawl.py, app.py, widget.js, eval/.

## Current measured results (no model, 130 questions)
route accuracy 100%, refusal 100%, adversarial blocked 100%, false refusal 0%, factual answer correct 65.4%, held-out pass 75.4% (optimistic: failures were fixed after being seen). With Gemini 3.1 Flash-Lite on an earlier version: held-out 72.3%.
Weakest categories: spelling_colloquial 33%, multi_page 33%, fact 62%, multilingual 76%.

## TASKS (in priority order)
1. **Structured facts layer** (answer quality). Extract rate tables (FD, RD, savings slabs), fees and limits into a table `facts.jsonl` {product, attribute, condition (tenure range / segment), value, url}. Answer exact-number questions from it with a citation. Add tenure-range matching: parse numbers and units in the query ("15 months 1 day to 18 months") and select the row whose range contains/equals it.
2. **Multi-page and comparison questions.** Decompose the query into sub-questions / product names, retrieve each, merge passages, cite both pages. Answer comparisons side by side.
3. **Typos and spoken wording.** Handle merged/split words ("fixeddeposit", "recuring"), more Hinglish terms (see LEX in aureka/lang.py). Optional: local embeddings with `sentence-transformers` (multilingual-e5-small) fused into RRF in retrieve.py; keep it optional and offline-capable.
4. **Conflict detection.** Find the same attribute with different values on different pages (e.g. personal loan max 15,00,000 vs 10,00,000; gold loan fee "1000" vs "1%"). Answer with both values + sources and flag it. Write `conflicts.json` for the admin page.
5. **Verifier tuning** (answer.py): treat "2 lac" = "2,00,000" = "2 lakh" as equal. Fall back to extractive only on real mismatches.
6. **Admin page**: a simple page listing unanswered/refused questions (from the audit log, PII already masked), thumbs up/down feedback endpoint, and conflicts list.
7. **Docs/deliverables**: threat model + adversarial test report (prompt injection, PII, jailbreak, fraud-social-engineering, off-topic), architecture + data-flow diagrams (Mermaid), API docs (OpenAPI), npm-style package for widget.js, README with limitations and cost estimate. Deployment to any free host (Render/Railway/Fly/EC2) and a load test of OUR deployment (e.g. locust, 20 concurrent users).
8. **Fresh held-out batch**: write ~40 NEW questions (verify each against data/pages.jsonl), add as split "heldout2", report those numbers.
9. UX: suggested questions, language toggle, keyboard/screen-reader accessibility (ARIA), voice input/output via browser Web Speech API.

## Done criteria
All tests pass; benchmark rerun with per-category results; heldout2 numbers reported honestly; no secrets in repo; README updated.

## Facts to remember
- The site contradicts itself in places; surface both values.
- The site blocks cloud/Colab IPs (403); crawl from a home machine.
- Question file format: {q, lang, route, kw (a|b alternatives), url, cat, split, turns}. Routes: info, refuse, secure, fraud, human, advice.
