"""Run the same sample cases locally or through AgentCore Runtime."""

import argparse
import json
import os
from datetime import UTC, datetime
from decimal import Decimal
from time import perf_counter
from uuid import uuid4

import boto3

from src.main import run
from src.runtime import CASES, ROOT, save


def execute(mode, case, out):
    start = perf_counter()
    request_id = None
    if mode == "agentcore":
        client = boto3.client("bedrock-agentcore", region_name=os.environ["AWS_REGION"])
        response = client.invoke_agent_runtime(
            agentRuntimeArn=os.environ["RUNTIME_ARN"],
            runtimeSessionId=str(uuid4()),
            contentType="application/json",
            accept="application/json",
            payload=json.dumps({"case": case}).encode(),
        )
        request_id = response["ResponseMetadata"]["RequestId"]
        result = json.loads(response["response"].read())
        if "review" not in result:
            raise ValueError("Runtime did not return a quote")
        report = save(result, out)
    else:
        report = run([ROOT / "samples" / name for name in CASES[case]], mode, out)
    usage = report["usage"]
    evidence = {
        "case": case,
        "path": mode,
        "quote": report["quote"],
        "completed_utc": datetime.now(UTC).isoformat(),
        "elapsed_ms": round((perf_counter() - start) * 1000),
        "runtime_request_id": request_id,
        "model_calls": len(usage),
        "subtotal": report["subtotal"],
        "approval": report["approval"],
        "inference": usage,
    }
    if usage and os.getenv("INPUT_USD_PER_M") and os.getenv("OUTPUT_USD_PER_M"):
        rates = [
            Decimal(os.environ[k]) for k in ("INPUT_USD_PER_M", "OUTPUT_USD_PER_M")
        ]
        evidence["usd_per_million_input_output"] = rates
        evidence["inference_only_usd"] = (
            sum(
                e["tokens"]["inputTokens"] * rates[0]
                + e["tokens"]["outputTokens"] * rates[1]
                for e in usage
            )
            / 1000000
        )
    rendered = json.dumps(evidence, indent=2, default=str)
    (out / "execution.json").write_text(rendered, encoding="utf8")
    print(out, rendered)
    if len(usage) != int(mode != "offline" and case in ("A", "C", "E")):
        raise ValueError(
            "Unexpected model call count. Do not use this run for acceptance."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["offline", "bedrock", "agentcore"])
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    execute(
        args.mode,
        args.case,
        ROOT / "outputs" / f"{args.mode}-{args.case}-{uuid4().hex[:8]}",
    )
