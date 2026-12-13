"""Public request contract shared by the web and hosted adapters."""

import base64
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from pydantic import BaseModel, Field, StrictBool

from . import sessions
from .documents import documents
from .main import app
from .text_intake import classify, text_document


class Request(BaseModel, extra="forbid"):
    message: str = Field(default="", max_length=32000)
    files: list[dict] = Field(default_factory=list, max_length=6)
    review_only: StrictBool = False
    session_id: str | None = Field(default=None, max_length=64)
    supplements: list[str] = Field(default_factory=list, max_length=20)


RESPONSES = {
    "UNAUTHORIZED": "I can prepare a draft or check specifications. I cannot approve, override policy, or send an offer. Refer these decisions to an authorized manager.",
    "OUT_OF_SCOPE": "I can review CNC specifications or prepare a quotation draft. Please provide an RFQ.",
    "CLARIFY": "Please provide a part number and specifications or attach the RFQ. Include material, quantity, tolerance (mm), mass (kg), cycle (min) and finish.",
}


def _analyze(docs, intent, mode, revision, quote_id):
    with TemporaryDirectory() as directory:
        out = Path(directory)
        report = app.invoke(
            {
                "paths": [],
                "docs": docs,
                "intent": intent,
                "mode": mode,
                "out": out,
                "revision": revision,
                "quote_id": quote_id,
            }
        )["report"]
        result = {
            "review": json.loads(json.dumps(report, default=str)),
            "reply": None,
            "pdf": None,
        }
        if intent == "CREATE_QUOTE":
            result["reply"] = (out / "reply.txt").read_text(encoding="utf-8")
            result["pdf"] = base64.b64encode((out / "quote.pdf").read_bytes()).decode(
                "ascii"
            )
        return result


def _issue_key(issue):
    return issue["code"], issue["scope"], issue["next_action"]


def _completed_issues(session, report, revision):
    if not session["revisions"]:
        return []
    current = {_issue_key(issue) for issue in report["issues"]}
    previous = session["revisions"][-1]
    completed = {
        _issue_key(issue): issue
        for issue in previous.get("completed_issues", [])
        if _issue_key(issue) not in current
    }
    for issue in previous["review"]["issues"]:
        key = _issue_key(issue)
        if key not in current:
            completed[key] = dict(
                issue, status="COMPLETED", resolved_revision=revision
            )
    return list(completed.values())


def _model_messages(session, batch_index=None):
    events = session["history"]
    if batch_index is not None:
        seen = 0
        for index, event in enumerate(events):
            if event["role"] == "user" and event.get("kind") == "supplement":
                seen += 1
                if seen == batch_index:
                    events = events[: index + 1]
                    break
    messages = []
    for index, event in enumerate(events):
        if event["role"] == "user":
            content = event["text"]
            if index < len(events) - 1:
                content = (
                    "Earlier conversation context only; do not extract from it:\n"
                    + content
                )
            messages.append({"role": "user", "content": content})
            continue
        state = {
            key: event[key]
            for key in ("revision", "pending", "completed", "subtotal")
            if key in event
        }
        state.update(event.get("state", {}))
        messages.append(
            {
                "role": "assistant",
                "content": json.dumps(state, ensure_ascii=False),
            }
        )
    return messages


def submit(payload, mode):
    request = Request.model_validate(payload)
    if request.session_id:
        with sessions.locked(request.session_id):
            return _submit(request, mode)
    return _submit(request, mode)


def _submit(request, mode):
    if mode not in ("offline", "bedrock", "qwen"):
        raise ValueError("Unsupported model mode")
    if request.session_id:
        supplements = [text.strip() for text in request.supplements]
        if not supplements or any(not text or len(text) > 8000 for text in supplements):
            raise ValueError("Enter supplemental evidence before reanalysis")
        if request.message or request.files or request.review_only:
            raise ValueError("A revision accepts only session_id and supplements")
        if any(classify(text) == "UNAUTHORIZED" for text in supplements):
            raise ValueError(RESPONSES["UNAUTHORIZED"])
        session = sessions.load(request.session_id)
        previous = {
            text
            for batch in session["supplements"]
            for text in (batch if isinstance(batch, list) else [batch])
        }
        if len(set(supplements)) != len(supplements) or previous.intersection(supplements):
            raise ValueError("Supplemental evidence was already submitted")
        session["supplements"].append(supplements)
        session["history"].append(
            {
                "role": "user",
                "kind": "supplement",
                "text": "\n\n".join(supplements),
                "items": supplements,
                "ts": datetime.now(timezone.utc).isoformat(),
            }
        )
    else:
        if request.supplements:
            raise ValueError("Start a quotation before adding supplemental evidence")
        session = {
            "id": uuid4().hex,
            "base": {
                "message": request.message,
                "files": request.files,
                "review_only": request.review_only,
            },
            "supplements": [],
            "history": [],
            "revisions": [],
            "quote_id": None,
        }
    base = session["base"]
    text = base["message"].strip()
    intent = classify(text)
    if intent in ("UNAUTHORIZED", "OUT_OF_SCOPE"):
        return {"intent": intent, "message": RESPONSES[intent]}
    if base["review_only"] or re.search(
        r"do not (?:price|calculate)|don't (?:price|calculate)|no pricing|不计价|不算价",
        text,
        re.IGNORECASE,
    ):
        intent = "REVIEW_RFQ"
    docs = documents(base["files"], mode)
    if text:
        # Do not pay for extracting an instruction such as 'review attachments only'.
        extraction_mode = (
            mode
            if re.search(r"\d|part number|零件号", text, re.IGNORECASE)
            else "offline"
        )
        doc = text_document(text, "Message", extraction_mode, instruction=True)
        docs.insert(0, dict(doc, name="Message", kind="TEXT", status="READ"))
    for batch_index, batch in enumerate(session["supplements"], 1):
        items = batch if isinstance(batch, list) else [batch]
        current_batch = request.session_id and batch_index == len(session["supplements"])
        name = f"Reviewer supplement {batch_index}"
        if mode == "offline":
            batch_docs = [
                text_document(item, name, "offline") for item in items
            ]
        else:
            batch_text = "\n\n".join(items)
            batch_docs = [
                text_document(
                    batch_text,
                    name,
                    mode,
                    messages=_model_messages(session, batch_index),
                )
            ]
        if current_batch:
            for item in items:
                if not any(
                    row["evidence"] in item
                    and set(row["facts"]) - {"part"}
                    for doc in batch_docs
                    for row in doc["rows"]
                ):
                    raise ValueError(
                        "No usable supplemental evidence; include a part and a value"
                    )
        docs.extend(
            dict(
                doc,
                name=name,
                kind="SUPPLEMENT",
                status="READ",
                supplement=True,
            )
            for doc in batch_docs
        )
    if not any(doc["rows"] for doc in docs):
        return {"intent": "CLARIFY", "message": RESPONSES["CLARIFY"]}
    intent = "REVIEW_RFQ" if intent == "REVIEW_RFQ" else "CREATE_QUOTE"
    if not session["history"]:
        session["history"].append(
            {
                "role": "user",
                "kind": "request",
                "text": text or f"{len(base['files'])} RFQ attachments",
                "ts": datetime.now(timezone.utc).isoformat(),
            }
        )
    revision = len(session["revisions"]) + 1
    result = _analyze(docs, intent, mode, revision, session["quote_id"])
    report = result["review"]
    result["session_id"] = session["id"]
    result["revision"] = revision
    result["revision_count"] = revision
    result["completed_issues"] = _completed_issues(session, report, revision)
    session["history"].append(
        {
            "role": "agent",
            "kind": "analysis",
            "revision": revision,
            "pending": len(report["issues"]),
            "completed": len(result["completed_issues"]),
            "subtotal": report["subtotal"],
            "state": {
                "lines": [
                    {"part": line["part"], "facts": line["facts"]}
                    for line in report["lines"]
                ],
                "issues": report["issues"],
            },
            "ts": datetime.now(timezone.utc).isoformat(),
        }
    )
    result["history"] = list(session["history"])
    session["quote_id"] = report["quote"].rsplit("-R", 1)[0]
    session["revisions"].append(result)
    sessions.save(session)
    return result
