"""Stateless Alibaba Cloud AgentCore demo: send A, B, C or D as the last chat message.

Also answers the generic health probes (GET /healthz, GET /ping) and the
Amazon-style POST /invocations contract, so one entry point fits either console.
"""

import asyncio
import json
import os
import re
import tempfile
import time
import uuid

from src.env import load_dotenv

HEALTH_PATHS = ("/healthz", "/ping", "/api/status", "/")
HELP = "Paste CNC part specifications to draft a quote, or ask for a review only. For examples send A (email), B (tables), C (all documents), D (drawing), E (clean email) or F (complete drawing)."


def case_of(text):
    # Only explicit, self-contained commands may load bundled data.
    match = re.fullmatch(
        r"(?:please\s+)?(?:(?:generate|prepare|run|show|load)\s+)?(?:a\s+quote\s+for\s+)?(?:case|sample|example|示例)\s*([A-F])[.!。]?|([A-F])",
        text.strip(),
        re.IGNORECASE,
    )
    return (match[1] or match[2]).upper() if match else None


def chat_answer(text, files):
    from src import runtime

    if not files and text.strip().lower() in ("hello", "help", "hi", "帮助"):
        return HELP
    sample = case_of(text) if not files else None
    if sample:
        return quote(sample)
    result = runtime.handle({"message": text, "files": files})
    if "message" in result:
        return result["message"]
    report = result["review"]
    if report["intent"] == "REVIEW_RFQ":
        actions = [
            f"- **{i['owner']}** · {i['scope']}: {i['next_action']}"
            for i in report["issues"]
        ]
        return (
            f"## {report['rfq']} | Review only\n\n{len(report['lines'])} parts checked. No pricing or drafts.\n\n"
            + ("\n".join(actions) or "No discrepancies detected.")
        )
    return format_report(result)


def quote(case):
    from src import runtime

    return format_report(runtime.handle({"case": case}))


def format_report(result):
    from decimal import Decimal

    review = result["review"]
    lines = review["lines"]
    priced = sum(line["price"] is not None for line in lines)
    subtotal = review["subtotal"]
    amount = (
        f"MYR {Decimal(subtotal):,.2f}"
        if subtotal is not None
        else "No price available"
    )
    approval = (
        "Manager review pending"
        if review["approval"] == "PENDING"
        else "Manager review not triggered"
    )
    body = [
        f"## {review['rfq']} | Draft quotation",
        f"**Priced subtotal: {amount}** · {priced} priced · {len(lines) - priced} on hold",
        f"{review['customer']} · {review['quote']} · {approval}",
        (
            f"Valid through {review['valid_until']} · Held parts excluded. Discounts are included in net prices."
            if priced
            else "Pricing is blocked. No offer has been issued."
        ),
    ]
    table = [
        "| Part | Material | Qty | Discount | Net unit | Total (MYR) |",
        "|:---|:---|---:|---:|---:|---:|",
    ]
    for line in lines:
        part, price = line["part"], line["price"]
        qty = line["facts"].get("qty")
        count = f"{Decimal(qty):,}" if qty is not None else "TBC"
        sources = [
            (row["source"], Decimal(row["facts"]["qty"]))
            for row in line["evidence"]
            if "qty" in row["facts"]
        ]
        if len({value for _, value in sources}) > 1:
            count = "Conflict"
            body.append(
                f"**{part}: confirm the order quantity**\n"
                + "\n".join(f"- {value:,} pcs: `{source}`" for source, value in sources)
            )
        prefix = f"| {part} | {line['facts'].get('material', 'TBC')} | {count} |"
        if price:
            table.append(
                f"{prefix} {price['discount']}% | {Decimal(price['net']):,.2f} | {Decimal(price['total']):,.2f} |"
            )
        else:
            table.append(f"{prefix} - | On hold | - |")
    body.append("\n".join(table))
    facts = {line["part"]: line["facts"] for line in lines}
    actions = {}
    for item in review["issues"]:
        action = (
            item["next_action"]
            .removeprefix("Notes: ")
            .replace("Confirm qty", "Confirm quantity")
        )
        scope = item["scope"]
        spec = facts.get(scope, {})
        if item["code"] == "NO_MACHINE_RATE" and "tol" in spec:
            action = f"Confirm feasibility and rate for ±{spec['tol']} mm"
        elif item["code"] == "NO_MATERIAL_RATE" and "material" in spec:
            action = f"Obtain a rate for {spec['material']}"
        elif item["code"] == "DELIVERY_UNCONFIRMED":
            action = "Confirm feasibility: " + action
        if scope != "RFQ":
            action = f"{scope}: {action}"
        actions.setdefault(item["owner"], []).append(action)
    if actions:
        queue = []
        for owner in sorted(actions, key=lambda name: name != "Customer"):
            queue.append(f"- **{owner}**: " + "; ".join(actions[owner]))
        body.extend(["## Decisions needed", "\n".join(queue)])
    for call in review["usage"]:
        tokens = call["tokens"]
        total = tokens.get("total_tokens", tokens.get("totalTokens", "n/a"))
        body.append(
            f"Model: {call['model']} · {total} tokens · {call['elapsed_ms']} ms (inference only)"
        )
    if not review["usage"]:
        body.append("No model calls in this run.")
    if priced or "Customer" in actions:
        email = "\n".join("> " + line for line in result["reply"].strip().splitlines())
        body.extend(["## Buyer email · draft only", email])
    else:
        body.append("Resolve the internal review items before contacting the buyer.")
    return "\n\n".join(body)


async def app(scope, receive, send):
    if scope["type"] != "http":
        raise RuntimeError("HTTP only")

    async def respond(status, body, mime=b"application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [(b"content-type", mime)],
            }
        )
        await send({"type": "http.response.body", "body": body})

    route = scope["method"], scope["path"]
    if route[0] == "GET" and route[1] in HEALTH_PATHS:
        return await respond(200, {"status": "ok"})
    if route == ("POST", "/invocations"):
        from src import runtime

        raw = bytearray()
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            raw.extend(event.get("body", b""))
            if len(raw) > 12 * 1024**2:
                return await respond(413, {"error": "Request too large"})
            if not event.get("more_body"):
                break
        try:
            result = await asyncio.to_thread(runtime.handle, json.loads(raw))
        except (ValueError, ImportError, ModuleNotFoundError, KeyError) as exc:
            body = {"status": "BLOCKED", "error": type(exc).__name__}
            if str(exc):
                body["detail"] = str(exc)[:200]
            return await respond(400 if isinstance(exc, ValueError) else 502, body)
        except Exception as exc:  # noqa: BLE001 - don't expose provider errors to clients
            print("Quotation failed:", type(exc).__name__, flush=True)
            return await respond(
                502, {"status": "BLOCKED", "error": type(exc).__name__}
            )
        result.pop("pdf", None)
        return await respond(200, result)
    if route != ("POST", "/openai/v1/chat/completions"):
        return await respond(404, {"error": "Not found"})
    raw = bytearray()
    while True:
        event = await receive()
        if event["type"] == "http.disconnect":
            return
        raw.extend(event.get("body", b""))
        if len(raw) > 12 * 1024**2:
            return await respond(413, {"error": "Request too large"})
        if not event.get("more_body"):
            break
    try:
        req = json.loads(raw)
        last = req["messages"][-1]
        text = last["content"]
        files = []
        if isinstance(text, list):
            chunks = []
            for block in text:
                if block.get("type") == "text":
                    chunks.append(block["text"])
                elif block.get("type") == "file":
                    f = block["file"]
                    files.append(
                        {
                            "name": f["filename"],
                            "data": f["file_data"].split(",", 1)[-1],
                        }
                    )
                else:
                    raise ValueError
            text = "\n".join(chunks)
        if last.get("attachments") or last.get("files"):
            raise ValueError
        if last["role"] != "user" or not isinstance(text, str):
            raise ValueError
    except (
        KeyError,
        TypeError,
        IndexError,
        AttributeError,
        ValueError,
        RecursionError,
    ):
        return await respond(400, {"error": {"message": "Expected a user message"}})
    streaming = bool(req.get("stream"))
    meta = {
        "id": "chatcmpl-" + uuid.uuid4().hex,
        "created": int(time.time()),
        "model": "cnc-quotation-agent",
    }

    def chunk(delta, reason):
        return (
            "data: "
            + json.dumps(
                {
                    **meta,
                    "object": "chat.completion.chunk",
                    "choices": [{"index": 0, "delta": delta, "finish_reason": reason}],
                }
            )
            + "\n\n"
        )

    if streaming:
        # Send the first bytes immediately: the gateway idle timeout must not fire
        # while the five-stage pipeline and the model call are still running.
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [
                    (b"content-type", b"text/event-stream"),
                    (b"cache-control", b"no-cache"),
                ],
            }
        )
        await send(
            {
                "type": "http.response.body",
                "body": b": processing\n\n",
                "more_body": True,
            }
        )

    error = None
    try:
        answer = await asyncio.to_thread(chat_answer, text, files)
    except Exception as exc:  # noqa: BLE001 - avoid returning customer data
        print("Quotation failed:", type(exc).__name__, str(exc), flush=True)
        detail = ""
        if isinstance(exc, (ValueError, ImportError, ModuleNotFoundError, KeyError)):
            detail = str(exc)[:160]
        suffix = f" ({detail})" if detail else ""
        error = f"Request blocked ({type(exc).__name__}{suffix}). Check the document format, evidence and provider configuration."
        answer = error

    message = {"role": "assistant", "content": answer}
    if streaming:
        body = chunk(message, None) + chunk({}, "stop") + "data: [DONE]\n\n"
        await send({"type": "http.response.body", "body": body.encode()})
        return
    if error:
        return await respond(502, {"error": {"message": error}})
    return await respond(
        200,
        {
            **meta,
            "object": "chat.completion",
            "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
        },
    )


if __name__ == "__main__":
    import uvicorn

    from src import runtime

    load_dotenv()
    # Default to qwen when a DashScope key is configured, otherwise fall back to
    # offline so an unconfigured deployment still answers (and never defaults to
    # bedrock, whose boto3 dependency is intentionally not bundled here).
    runtime.RUNTIME_MODE = os.getenv(
        "RUNTIME_MODE", "qwen" if os.getenv("DASHSCOPE_API_KEY") else "offline"
    )
    os.environ.setdefault(
        "LLM_LOG_DIR", os.path.join(tempfile.gettempdir(), "quotation-logs")
    )
    port = int(os.getenv("PORT", "8080"))
    print(f"READY on 0.0.0.0:{port} mode={runtime.RUNTIME_MODE}", flush=True)
    uvicorn.run(app, host="0.0.0.0", port=port, lifespan="off", timeout_keep_alive=75)
