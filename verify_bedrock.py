"""
Step-1 connectivity verifier.
Run:  python verify_bedrock.py
Proves: (1) AWS credentials are valid  (2) a REAL Bedrock model returns a response.
"""
import os
import sys
import boto3

REGION = os.environ.get("AWS_REGION") or "ap-southeast-1"

# Models to try, in priority order. Nova is auto-enabled; Claude may need a request form.
MODELS = [
    ("amazon.nova-lite-v1:0",  "Nova Lite (auto-access, recommended for demo)"),
    ("amazon.nova-2-lite-v1:0", "Nova 2 Lite"),
    ("amazon.nova-micro-v1:0", "Nova Micro (cheapest)"),
    ("anthropic.claude-haiku-4-5-20251001-v1:0", "Claude Haiku 4.5 (needs access request)"),
]


def check_identity():
    sts = boto3.client("sts", region_name=REGION)
    ident = sts.get_caller_identity()
    print("[OK] Credentials valid:")
    print(f"     Account : {ident['Account']}")
    print(f"     ARN     : {ident['Arn']}")
    print(f"     Region  : {REGION}")
    return True


def try_model(model_id, label):
    rt = boto3.client("bedrock-runtime", region_name=REGION)
    print(f"\n[Trying] {model_id}  ({label})")
    try:
        resp = rt.converse(
            modelId=model_id,
            messages=[
                {"role": "user",
                 "content": [{"text": "Reply with exactly: Bedrock is connected."}]}
            ],
            inferenceConfig={"maxTokens": 50, "temperature": 0},
        )
        text = resp["output"]["message"]["content"][0]["text"]
        req_id = resp["ResponseMetadata"]["RequestId"]
        print(f"[OK] REAL Bedrock response received:")
        print(f"     Model    : {model_id}")
        print(f"     RequestId: {req_id}")
        print(f"     Reply    : {text!r}")
        return True
    except Exception as e:
        msg = str(e)
        # Friendly diagnosis for common failures
        if "AccessDeniedException" in msg or "AccessDenied" in msg:
            hint = "  -> IAM user lacks bedrock:InvokeModel permission (attach AmazonBedrockFullAccess)."
        elif "ModelNotEnabled" in msg or "no access" in msg.lower():
            hint = "  -> Model not enabled. AWS Console -> Bedrock -> Model access -> enable it."
        elif "not found in region" in msg or "not available" in msg.lower():
            hint = f"  -> {model_id} not available in {REGION}; try another model or region."
        else:
            hint = ""
        print(f"[FAIL] {type(e).__name__}: {msg[:200]}")
        if hint:
            print(hint)
        return False


def main():
    print("=" * 60)
    print("Bedrock connectivity check (Step 1)")
    print("=" * 60)

    # 1. credentials
    try:
        check_identity()
    except Exception as e:
        print(f"[FAIL] Credentials invalid: {type(e).__name__}: {e}")
        print("  -> Set AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY, or run 'aws configure'.")
        sys.exit(1)

    # 2. model call
    ok = any(try_model(mid, label) for mid, label in MODELS)
    print("\n" + "=" * 60)
    if ok:
        print("RESULT: PASS - real Bedrock model is callable. Step 1 done.")
        sys.exit(0)
    else:
        print("RESULT: FAIL - no model callable. Fix model access / permissions, then re-run.")
        sys.exit(2)


if __name__ == "__main__":
    main()
