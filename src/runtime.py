"""AgentCore HTTP contract for the four packaged sample sets only."""

import asyncio
import base64
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from .main import run

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "rfq_email.txt",
    "part_list.xlsx",
    "part_spec.pptx",
    "drawing_CVR-310_RevB.pdf",
)
CASES = {"A": FILES[:1], "B": FILES[1:3], "C": FILES, "D": FILES[-1:]}
RUNTIME_MODE = os.environ.get("RUNTIME_MODE", "bedrock")


def handle(payload):
    if (
        not isinstance(payload, dict)
        or set(payload) != {"case"}
        or not isinstance(payload["case"], str)
        or payload["case"] not in CASES
    ):
        raise ValueError("Expected one case A-D")
    files = [ROOT / "samples" / name for name in CASES[payload["case"]]]
    with TemporaryDirectory() as directory:
        out = Path(directory)
        run(files, RUNTIME_MODE, out)
        return {
            "review": json.loads((out / "review.json").read_text(encoding="utf8")),
            "reply": (out / "reply.txt").read_text(encoding="utf8"),
            "pdf": base64.b64encode((out / "quote.pdf").read_bytes()).decode("ascii"),
        }


def save(result, out):
    report = result["review"]
    pdf = base64.b64decode(result["pdf"], validate=True)
    if (
        report["mode"] not in ("bedrock", "qwen")
        or not pdf.startswith(b"%PDF")
        or report["rfq"] not in result["reply"]
    ):
        raise ValueError("Invalid runtime result")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "artifacts"
        stage.mkdir()
        (stage / "review.json").write_text(
            json.dumps(report, indent=2), encoding="utf8"
        )
        (stage / "reply.txt").write_text(result["reply"], encoding="utf8")
        (stage / "quote.pdf").write_bytes(pdf)
        stage.rename(out)
    return report


async def app(scope, receive, send):
    route = scope["method"], scope["path"]
    status, body = 404, {"error": "Unknown route"}
    if route == ("GET", "/ping"):
        status, body = 200, {"status": "Healthy"}
    elif route == ("POST", "/invocations"):
        data = bytearray()
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            data.extend(event["body"])
            if len(data) > 1024:
                status, body = 413, {"error": "Case selector only"}
                break
            if not event.get("more_body"):
                try:
                    body = await asyncio.to_thread(handle, json.loads(data))
                    status = 200
                except Exception as exc:  # noqa: BLE001 - redact internal errors at HTTP boundary
                    status, body = (
                        400 if isinstance(exc, ValueError) else 500,
                        {"status": "BLOCKED", "error": type(exc).__name__},
                    )
                break
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [(b"content-type", b"application/json")],
        }
    )
    await send({"type": "http.response.body", "body": json.dumps(body).encode()})
