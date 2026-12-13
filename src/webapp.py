"""Local review UI and demo API; preserves the AgentCore HTTP contract."""

import asyncio
import json
import mimetypes
import os
from time import perf_counter

from . import sessions
from .env import load_dotenv
from .intake import submit
from .runtime import CASES, ROOT, example, packaged
from .runtime import app as agentcore_app

WEB = ROOT / "web"
MODES = {"offline", "qwen", "bedrock"}


def quote(payload):
    if (
        not isinstance(payload, dict)
        or not isinstance(payload.get("mode"), str)
        or payload["mode"] not in MODES
    ):
        raise ValueError("Select offline, qwen or bedrock")
    start = perf_counter()
    request = payload.copy()
    mode = request.pop("mode")
    result = packaged(request, mode) if "case" in request else submit(request, mode)
    result["elapsed_ms"] = round((perf_counter() - start) * 1000)
    return result


def status():
    return {
        "offline": True,
        "qwen": bool(
            os.environ.get("DASHSCOPE_API_KEY") or os.environ.get("QWEN_API_KEY")
        ),
        "qwen_model": os.environ.get("QWEN_MODEL_ID", "qwen-plus"),
        "bedrock": bool(
            os.environ.get("BEDROCK_MODEL_ID") and os.environ.get("AWS_REGION")
        ),
    }


async def respond(send, code, body, content_type="application/json"):
    data = body if isinstance(body, bytes) else json.dumps(body, default=str).encode()
    await send(
        {
            "type": "http.response.start",
            "status": code,
            "headers": [
                (b"content-type", content_type.encode()),
                (b"cache-control", b"no-store"),
                (b"x-content-type-options", b"nosniff"),
            ],
        }
    )
    await send({"type": "http.response.body", "body": data})


async def app(scope, receive, send):
    if scope["type"] != "http":
        await agentcore_app(scope, receive, send)
        return
    method, path = scope["method"], scope["path"]
    if method == "GET" and path in {f"/api/examples/{case}" for case in CASES}:
        await respond(send, 200, example(path[-1]))
        return
    if method == "GET" and path.startswith("/api/sessions/"):
        parts = path.strip("/").split("/")
        try:
            if len(parts) not in (3, 4):
                raise ValueError("Invalid session path")
            session = sessions.load(parts[2])
            index = len(session["revisions"]) - 1 if len(parts) == 3 else int(parts[3]) - 1
            if index < 0:
                raise IndexError("Invalid revision")
            result = dict(session["revisions"][index])
            result["revision_count"] = len(session["revisions"])
            await respond(send, 200, result)
        except (ValueError, IndexError):
            await respond(send, 404, {"error": "Session revision not found"})
        return
    if method == "GET" and path == "/api/status":
        await respond(send, 200, status())
        return
    if method == "POST" and path == "/api/quote":
        data = bytearray()
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            data.extend(event["body"])
            if len(data) > 12 * 1024**2:
                await respond(send, 413, {"error": "Request too large"})
                return
            if not event.get("more_body"):
                break
        try:
            result = await asyncio.to_thread(quote, json.loads(data))
            await respond(send, 200, result)
        except ValueError as exc:
            await respond(send, 400, {"error": str(exc)})
        except Exception as exc:  # noqa: BLE001 - redact provider details
            await respond(
                send,
                500,
                {
                    "error": f"Quotation blocked: {type(exc).__name__}. Check model configuration and review the server log."
                },
            )
        return
    if method == "GET" and path in (
        "/",
        "/index.html",
        "/styles.css",
        "/app.js",
        "/favicon.svg",
    ):
        name = "index.html" if path == "/" else path.removeprefix("/")
        file = WEB / name
        if file.is_file():
            content_type = (
                mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            )
            if (
                content_type.startswith("text/")
                or content_type == "application/javascript"
            ):
                content_type += "; charset=utf-8"
            await respond(send, 200, file.read_bytes(), content_type)
            return
    if path.startswith("/api/") or path in ("/ping", "/invocations"):
        await agentcore_app(scope, receive, send)
        return
    await respond(send, 404, {"error": "Not found"})


load_dotenv()
