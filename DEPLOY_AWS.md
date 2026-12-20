# Deploying AUreka Bot on the hackathon AWS account (Mumbai, no Bedrock)

Organisers' rules (email, 19 Dec): Bedrock is NOT enabled. EC2 and API Gateway are allowed only in **Mumbai (ap-south-1)**.
Allowed EC2 types: t2, t3, t3a, t4g (small types only), and m5 / m6i / c5 in large or xlarge. Keep every resource in ap-south-1.
The OpenAI API key (with credits) is the allowed model. Keep it in AWS Secrets Manager, never in code, files, email or chat.

## 1. Activate the OpenAI key
platform.openai.com -> pick the API organisation -> follow the activation prompts -> Billing -> Credit grants (check credits).
Note a model name that your key can use (Platform -> Models / the playground). Newer models may require
`max_completion_tokens` instead of `max_tokens`: set `AUREKA_OPENAI_TOKEN_PARAM=max_completion_tokens`.

## 2. Store the key in Secrets Manager (region ap-south-1)
Console -> Secrets Manager -> Store a new secret -> "Other type of secret" -> key `OPENAI_API_KEY`, value = your key -> name `aureka/openai`.
(If the console says access denied, ask the organisers for Secrets Manager permission.)

## 3. Launch the server
Console (region ap-south-1) -> EC2 -> Launch instance: Ubuntu 22.04/24.04, type **t3.medium** (4 GB RAM; the index is ~300 MB; use t3a.medium or
m5.large if t3.medium is refused), 20 GB disk. Security group: allow SSH (22) from your IP only, and HTTP 80 (or 8000) from anywhere.
IAM role for the instance: allow `secretsmanager:GetSecretValue` on `aureka/openai` only.

## 4. Install (on the instance)
```
sudo apt update && sudo apt install -y python3-pip python3-venv unzip
unzip aureka_bot_*.zip && cd aureka_bot
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt gunicorn boto3
# copy data/pages.jsonl into data/ (scp from your laptop), then:
python build_index.py
```
## 5. Run
```
export AWS_REGION=ap-south-1
export AUREKA_LLM=openai
export AUREKA_OPENAI_SECRET_ID=aureka/openai
export AUREKA_OPENAI_MODEL=<model name from step 1>
export AUREKA_ADMIN_TOKEN=<long random string>
gunicorn -w 2 -b 0.0.0.0:8000 app:app
```
Use systemd or `nohup` so it survives logout. Test: `curl http://<public-ip>:8000/v1/health`.
Embed: `<script src="http://<public-ip>:8000/widget.js" data-api="http://<public-ip>:8000" defer></script>`.
(Optional) API Gateway (Mumbai only) in front of the instance for a stable HTTPS URL.

## 6. Load test (own server only, never au.bank.in)
Run from your laptop with `locust` or `hey` against `http://<public-ip>:8000/v1/chat` with 10-20 users for 2 minutes; record p50/p95 latency,
errors and requests per second. Run once with `AUREKA_LLM=none` and once with the model.

## 7. Safety
- Do not upload `pages.jsonl` or keys to public places. Stop the instance when not demoing to save credits.
- Rotate any AWS keys that appeared in screenshots earlier.
- Tell the judges which model is used and that the question text (PII-masked) plus public page text is sent to OpenAI.
