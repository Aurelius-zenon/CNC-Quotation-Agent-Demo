"""Public request contract shared by the web and hosted adapters."""

import base64
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import BaseModel, Field, StrictBool

from .documents import documents
from .main import app
from .text_intake import classify, text_document


class Request(BaseModel, extra="forbid"):
    message: str = Field(default="", max_length=32000)
    files: list[dict] = Field(default_factory=list, max_length=6)
    review_only: StrictBool = False


RESPONSES = {
    "UNAUTHORIZED": "I can prepare a draft or check specifications. I cannot approve, override policy, or send an offer. Refer these decisions to an authorized manager.",
    "OUT_OF_SCOPE": "I can review CNC specifications or prepare a quotation draft. Please provide an RFQ.",
    "CLARIFY": "Please provide a part number and specifications or attach the RFQ. Include material, quantity, tolerance (mm), mass (kg), cycle (min) and finish.",
}


def submit(payload, mode):
    request = Request.model_validate(payload)
    if mode not in ("offline", "bedrock", "qwen"):
        raise ValueError("Unsupported model mode")
    text = request.message.strip()
    intent = classify(text)
    if intent in ("UNAUTHORIZED", "OUT_OF_SCOPE"):
        return {"intent": intent, "message": RESPONSES[intent]}
    if request.review_only or re.search(
        r"do not (?:price|calculate)|don't (?:price|calculate)|no pricing|不计价|不算价",
        text,
        re.IGNORECASE,
    ):
        intent = "REVIEW_RFQ"
    docs = documents(request.files, mode)
    if text:
        # Do not pay for extracting an instruction such as 'review attachments only'.
        extraction_mode = (
            mode
            if re.search(r"\d|part number|零件号", text, re.IGNORECASE)
            else "offline"
        )
        doc = text_document(text, "Message", extraction_mode, instruction=True)
        docs.insert(0, dict(doc, name="Message", kind="TEXT", status="READ"))
    if not any(doc["rows"] for doc in docs):
        return {"intent": "CLARIFY", "message": RESPONSES["CLARIFY"]}
    intent = "REVIEW_RFQ" if intent == "REVIEW_RFQ" else "CREATE_QUOTE"
    with TemporaryDirectory() as directory:
        out = Path(directory)
        report = app.invoke(
            {"paths": [], "docs": docs, "intent": intent, "mode": mode, "out": out}
        )["report"]
        result = {
            "review": json.loads(json.dumps(report, default=str)),
            "reply": None,
            "pdf": None,
        }
        if intent == "CREATE_QUOTE":
            result["reply"] = (out / "reply.txt").read_text(encoding="utf8")
            result["pdf"] = base64.b64encode((out / "quote.pdf").read_bytes()).decode(
                "ascii"
            )
        return result
