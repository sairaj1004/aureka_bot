"""Checks which Bedrock model ID works for you. Run after setting AWS credentials + AWS_REGION in the same window."""
import os, boto3
region = os.environ.get("AWS_REGION", "ap-southeast-2")
c = boto3.client("bedrock-runtime", region_name=region)
print("region:", region)
for mid in ["anthropic.claude-haiku-5-5", "apac.anthropic.claude-haiku-5-5", "au.anthropic.claude-haiku-5-5", "global.anthropic.claude-haiku-5-5"]:
    try:
        r = c.converse(modelId=mid, messages=[{"role": "user", "content": [{"text": "Say hello in Hindi in one line."}]}],
                       inferenceConfig={"maxTokens": 60})
        print("WORKS:", mid, "->", r["output"]["message"]["content"][0]["text"].strip())
        print('Now set:  AUREKA_BEDROCK_MODEL =', mid)
        break
    except Exception as e:
        print("FAIL:", mid, "|", type(e).__name__, str(e)[:200])
