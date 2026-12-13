import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.main import run

EMAIL = Path("samples/rfq_email.txt")


@pytest.fixture
def fake(monkeypatch):
    monkeypatch.setenv("AWS_REGION", "ap-southeast-1")
    monkeypatch.setenv("BEDROCK_MODEL_ID", "example")
    # This fixture exercises the bedrock path; pin it explicitly rather than
    # relying on the module default (which is offline for safe deployment).
    monkeypatch.setattr("src.runtime.RUNTIME_MODE", "bedrock")
    client = Mock()
    monkeypatch.setattr("boto3.client", lambda *a, **kw: client)
    facts = {
        "parts": ["BRK-100", "SHF-220", "CVR-310", "SPC-050", "HSG-400"],
        "discount_percent": 15,
        "delivery_request": "Delivery needed in 6 weeks to our Shah Alam plant.",
    }
    client.converse.return_value = {
        "stopReason": "end_turn",
        "output": {"message": {"content": [{"text": json.dumps(facts)}]}},
        "usage": {"inputTokens": 100, "outputTokens": 50},
        "ResponseMetadata": {"RequestId": "mock-only"},
    }
    return client.converse


@pytest.mark.parametrize("fault", ["timeout", "bad_json", "missing", "truncated"])
def test_fail_closed(fake, tmp_path, fault):
    block = fake.return_value["output"]["message"]["content"][0]
    if fault == "timeout":
        fake.side_effect = TimeoutError()
    if fault == "bad_json":
        block["text"] = "not JSON"
    if fault == "missing":
        block["text"] = block["text"].replace('"BRK-100", ', "")
    if fault == "truncated":
        fake.return_value["stopReason"] = "max_tokens"
    with pytest.raises((ValueError, TimeoutError)):
        run([EMAIL], "bedrock", tmp_path)
    assert json.loads((tmp_path / "review.json").read_text(encoding="utf-8"))["status"] == "BLOCKED"
    assert not (tmp_path / "quote.pdf").exists()


@pytest.mark.parametrize(
    "case,subtotal,calls",
    [("A", "74679.00", 1), ("B", "74679.00", 0), ("C", "24329.00", 1), ("D", None, 0)],
)
def test_runtime(fake, tmp_path, case, subtotal, calls):
    from src.runtime import handle, save

    result = handle({"case": case})
    report = save(result, tmp_path / "result")
    assert report["subtotal"] == subtotal and report["mode"] == "bedrock"
    assert (tmp_path / "result/quote.pdf").read_bytes().startswith(b"%PDF")
    assert "RFQ-" in (tmp_path / "result/reply.txt").read_text(encoding="utf-8")
    assert fake.call_count == len(report["usage"]) == calls
    if calls:
        assert report["usage"][0]["request_id"] == "mock-only"
        assert report["usage"][0]["tokens"]["inputTokens"] == 100
        assert report["usage"][0]["elapsed_ms"] >= 0


def test_no_remote_mode_override():
    from src.runtime import handle

    with pytest.raises(ValueError):
        handle({"case": "A", "mode": "offline"})


def test_deploy_contract():
    import botocore.session
    from botocore.validate import validate_parameters

    from deploy import config

    shape = (
        botocore.session.get_session()
        .get_service_model("bedrock-agentcore-control")
        .operation_model("CreateAgentRuntime")
        .input_shape
    )
    validate_parameters(
        config(
            "demo-bucket",
            "code.zip",
            "arn:aws:iam::123456789012:role/demo",
            "model",
            "demo",
        ),
        shape,
    )


# --- Alibaba Cloud DashScope / Qwen provider (OpenAI-compatible) -------------

def _qwen_response(facts):
    from types import SimpleNamespace

    msg = SimpleNamespace(content=json.dumps(facts))
    usage = SimpleNamespace(
        prompt_tokens=120, completion_tokens=60, total_tokens=180
    )
    return SimpleNamespace(
        choices=[SimpleNamespace(message=msg)], usage=usage, id="chatcmpl-mock"
    )


QWEN_FACTS = {
    "parts": ["BRK-100", "SHF-220", "CVR-310", "SPC-050", "HSG-400"],
    "discount_percent": 15,
    "delivery_request": "Delivery needed in 6 weeks to our Shah Alam plant.",
}


@pytest.fixture
def qwen(monkeypatch):
    monkeypatch.setenv("DASHSCOPE_API_KEY", "test-key")
    client = Mock()
    client.chat.completions.create.return_value = _qwen_response(QWEN_FACTS)
    monkeypatch.setattr("openai.OpenAI", lambda **kw: client)
    return client.chat.completions.create


def test_qwen_success(qwen, tmp_path):
    from src.main import run

    run([EMAIL], "qwen", tmp_path)
    r = json.loads((tmp_path / "review.json").read_text(encoding="utf-8"))
    assert r["subtotal"] == "74679.00" and r["mode"] == "qwen"
    assert len(r["usage"]) == 1
    assert r["usage"][0]["provider"] == "qwen"
    assert r["usage"][0]["tokens"]["total_tokens"] == 180
    assert "key" not in r["usage"][0]["tokens"]
    assert (tmp_path / "quote.pdf").exists()
    assert qwen.call_count == 1


def test_qwen_conversation_messages(qwen):
    from src.llm import infer_qwen

    messages = [
        {"role": "user", "content": "Initial RFQ"},
        {"role": "assistant", "content": "Current state"},
        {"role": "user", "content": "CVR-310 qty 800"},
    ]
    infer_qwen(messages[-1]["content"], messages=messages)
    sent = qwen.call_args.kwargs["messages"]
    assert sent[0]["role"] == "system" and sent[1:] == messages


def test_bedrock_conversation_messages(fake):
    from src.llm import infer_bedrock

    messages = [
        {"role": "user", "content": "Initial RFQ"},
        {"role": "assistant", "content": "Current state"},
        {"role": "user", "content": "CVR-310 qty 800"},
    ]
    infer_bedrock(messages[-1]["content"], messages=messages)
    assert fake.call_args.kwargs["messages"] == [
        {"role": item["role"], "content": [{"text": item["content"]}]}
        for item in messages
    ]


def test_qwen_missing_key(tmp_path, monkeypatch):
    from src.main import run

    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    monkeypatch.delenv("QWEN_API_KEY", raising=False)
    with pytest.raises(Exception, match="DASHSCOPE_API_KEY"):
        run([EMAIL], "qwen", tmp_path)
    assert not (tmp_path / "quote.pdf").exists()
