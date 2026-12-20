"""Finds every Bedrock model your account can actually call (cheap one-line test per model).
Usage: python test_models.py   (AWS credentials must be set in this window)"""
import os, boto3
KEYS = ("haiku", "sonnet", "luna", "gpt", "glm", "kimi", "ergo", "grok", "nova")
regions = list(dict.fromkeys([os.environ.get("AWS_REGION", "ap-southeast-2"), "ap-south-1", "us-east-1"]))
works = []
for reg in regions:
    print("\n=== region", reg)
    try:
        b = boto3.client("bedrock", region_name=reg)
        ids = {m["modelId"] for m in b.list_foundation_models()["modelSummaries"]}
        ids |= {p["inferenceProfileId"] for p in b.list_inference_profiles()["inferenceProfileSummaries"]}
    except Exception as e:
        print("  list failed:", type(e).__name__, str(e)[:160]); continue
    cand = sorted(i for i in ids if any(k in i.lower() for k in KEYS) and "embed" not in i.lower() and "image" not in i.lower())
    print("  candidates:", len(cand))
    rt = boto3.client("bedrock-runtime", region_name=reg)
    for mid in cand[:30]:
        try:
            r = rt.converse(modelId=mid, messages=[{"role": "user", "content": [{"text": "Say hello in Hindi, one line."}]}], inferenceConfig={"maxTokens": 40})
            print("  WORKS:", mid, "->", r["output"]["message"]["content"][0]["text"].strip()[:60]); works.append((reg, mid))
        except Exception as e:
            msg = str(e).split(": ", 1)[-1][:70]
            print("  no:", mid, "|", type(e).__name__, msg)
print("\nSUMMARY - models that work:", works or "none")
