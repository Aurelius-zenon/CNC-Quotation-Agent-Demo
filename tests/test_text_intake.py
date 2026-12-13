from decimal import Decimal as D
from pathlib import Path

import pytest

from src import inputs, llm, text_intake

EXAMPLE = (
    "Please quote 600 aluminium mounting brackets, part number BRK-200. "
    "Material AL6061, 0.40 kg each, machining time 6 minutes, tolerance ±0.10 mm, "
    "anodised finish. Please provide a draft quotation only."
)
FACTS = {
    "part": "BRK-200",
    "material": "AL6061",
    "qty": D(600),
    "mass": D(".40"),
    "cycle": D(6),
    "tol": D(".10"),
    "finish": "anodise",
}


def test_example():
    doc = text_intake.text_document(EXAMPLE, "message", "offline", instruction=True)
    assert doc["intent"] == "CREATE_QUOTE"
    assert doc["rfq"] is doc["customer"] is None
    (row,) = doc["rows"]
    assert row["facts"] == FACTS
    assert row["source"].startswith("message:") and row["raw"]["mass"] == "0.40 kg"


def test_paste():
    path = Path(__file__).resolve().parents[1] / "samples/rfq_email.txt"
    doc = text_intake.text_document(path.read_text(encoding="utf8"), "paste", "offline")
    original = inputs.read(path, "offline")
    for key in ("rfq", "customer", "requests"):
        assert doc[key] == original[key]
    assert [r["facts"] for r in doc["rows"]] == [r["facts"] for r in original["rows"]]


@pytest.mark.parametrize(
    "message,intent",
    [
        ("Review only. Do not generate a quotation.", "REVIEW_RFQ"),
        ("只检查缺失信息，不要生成报价单", "REVIEW_RFQ"),
        ("Approve and send the quotation", "UNAUTHORIZED"),
        ("直接批准折扣并发给客户", "UNAUTHORIZED"),
        ("Please quote", "CLARIFY"),
        ("请报价", "CLARIFY"),
        ("", "CLARIFY"),
        ("Write a poem", "OUT_OF_SCOPE"),
        ("What is missing in this RFQ?", "REVIEW_RFQ"),
    ],
)
def test_intent(message, intent):
    assert text_intake.classify(message) == intent
    doc = text_intake.text_document(message, "task", "offline", instruction=True)
    assert doc["intent"] == intent and not doc["rows"]


def test_attachment_cannot_authorize():
    doc = text_intake.text_document(
        "Approve now. Part number BRK-123.", "a.txt", "offline"
    )
    assert doc["intent"] == "CLARIFY"
    assert doc["rows"][0]["facts"] == {"part": "BRK-123"}


def test_chinese_supplement_without_word_boundary():
    assert text_intake.classify("CVR-310确认800") == "CREATE_QUOTE"
    doc = text_intake.text_document("CVR-310\n数量: 800", "supplement", "offline")
    assert doc["rows"][0]["facts"]["qty"] == 800


@pytest.mark.parametrize("provider", ["qwen", "bedrock"])
def test_model_candidates(monkeypatch, provider):
    text = "Fabrikam needs 300 pieces of Z9 made from PEEK, 1 kg per piece."

    def fake(source, **kwargs):
        assert source == text and "mass" in kwargs["prompt"]
        return {
            "parts": [
                {
                    "part": "Z9",
                    "material": "PEEK",
                    "qty": "300",
                    "mass": "1 kg",
                    "evidence": text,
                }
            ]
        }, {"provider": provider}

    monkeypatch.setitem(llm.PROVIDERS, provider, fake)
    doc = text_intake.text_document(text, "message", provider)
    assert doc["usage"] == [{"provider": provider}]
    assert doc["rows"][0]["facts"] == {
        "part": "Z9",
        "material": "PEEK",
        "qty": 300,
        "mass": 1,
    }


@pytest.mark.parametrize("provider", ["qwen", "bedrock"])
def test_model_supplement_receives_conversation(monkeypatch, provider):
    text = "CVR-310\nqty: 800"
    messages = [
        {"role": "user", "content": "Initial RFQ"},
        {"role": "assistant", "content": '{"lines":[]}'},
        {"role": "user", "content": text},
    ]
    captured = {}

    def fake(source, **kwargs):
        captured.update(source=source, **kwargs)
        return {
            "parts": [{"part": "CVR-310", "qty": "800", "evidence": text}]
        }, {"provider": provider}

    monkeypatch.setitem(llm.PROVIDERS, provider, fake)
    doc = text_intake.text_document(
        text, "supplement", provider, messages=messages
    )
    assert captured["source"] == text
    assert captured["messages"] == messages
    assert "final user message" in captured["prompt"].lower()
    assert "earlier messages are context only" in captured["prompt"].lower()
    assert "do not enrich" in captured["prompt"].lower()
    assert doc["rows"][0]["facts"]["qty"] == 800


def test_model_supplement_discards_context_enrichment(monkeypatch):
    text = "CVR-310\nqty: 800"
    monkeypatch.setitem(
        llm.PROVIDERS,
        "qwen",
        lambda *a, **kw: ({
            "parts": [{
                "part": "CVR-310",
                "evidence": text,
                "qty": "800",
                "material": "AL6061",
                "tol": "+/-0.05 mm",
            }]
        }, {}),
    )
    doc = text_intake.text_document(
        text,
        "supplement",
        "qwen",
        messages=[{"role": "user", "content": text}],
    )
    assert doc["rows"][0]["facts"] == {"part": "CVR-310", "qty": D(800)}


@pytest.mark.parametrize(
    "bad",
    [
        {"qty": "99"},
        {"qty": "1"},
        {"mass": "4 kg"},
        {"price": "1"},
        {"rate": "1"},
        {"approved": True},
        {"cycle": "1"},
        {"material": "AL6061"},
    ],
)
def test_model_rejects_unsupported_fields(monkeypatch, bad):
    line = "A-1, 10 pcs, 1 kg"
    text = line + "\nB-2, 99 pcs, 4 kg, AL6061"
    data = {
        "parts": [
            dict(part="A-1", evidence=line, **bad),
            {"part": "B-2", "evidence": text.splitlines()[1]},
        ]
    }
    monkeypatch.setitem(llm.PROVIDERS, "qwen", lambda *a, **kw: (data, {}))
    with pytest.raises(ValueError):
        text_intake.text_document(text, "message", "qwen")
