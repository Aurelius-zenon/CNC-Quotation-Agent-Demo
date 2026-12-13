import json
from io import BytesIO
from unittest.mock import Mock


def test_remote_result(monkeypatch, tmp_path):
    from rehearse import execute
    from src.runtime import handle

    # A remote (agentcore) result must come from a bedrock/qwen run so that
    # save() accepts it; case B makes no model call, so no AWS env is needed.
    monkeypatch.setattr("src.runtime.RUNTIME_MODE", "bedrock")
    client = Mock()
    client.invoke_agent_runtime.return_value = {
        "response": BytesIO(json.dumps(handle({"case": "B"})).encode()),
        "ResponseMetadata": {"RequestId": "mock-runtime"},
    }
    monkeypatch.setenv("RUNTIME_ARN", "mock")
    monkeypatch.setenv("AWS_REGION", "ap-southeast-1")
    monkeypatch.setattr("rehearse.boto3.client", lambda *a, **k: client)
    out = tmp_path / "remote"
    execute("agentcore", "B", out)
    evidence = json.loads((out / "execution.json").read_text())
    assert evidence["runtime_request_id"] == "mock-runtime"
    assert evidence["case"] == "B" and evidence["model_calls"] == 0
    assert json.loads(client.invoke_agent_runtime.call_args.kwargs["payload"]) == {
        "case": "B"
    }


def test_local_case(tmp_path):
    from rehearse import execute

    execute("offline", "C", tmp_path)
    evidence = json.loads((tmp_path / "execution.json").read_text())
    assert evidence["runtime_request_id"] is None and evidence["model_calls"] == 0
    assert evidence["subtotal"] == "24329.00"
