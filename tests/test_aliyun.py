import asyncio

import httpx


def test_agent(monkeypatch):
    import aliyun_server
    from src import runtime

    monkeypatch.setattr(runtime, "RUNTIME_MODE", "offline")

    async def check():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=aliyun_server.app), base_url="http://test"
        ) as client:
            for probe in ("/api/status", "/healthz", "/ping", "/"):
                response = await client.get(probe)
                assert response.status_code == 200, probe
                assert response.json() == {"status": "ok"}
            assert (await client.get("/unknown")).status_code == 404
            path = "/openai/v1/chat/completions"
            payload = {"messages": [{"role": "user", "content": "C"}]}
            r = await client.post(path, json=payload)
            text = r.json()["choices"][0]["message"]["content"]
            assert "MYR 24,329.00" in text[:200]
            assert "2 priced" in text and "3 on hold" in text
            assert "CVR-310" in text and "800" in text and "1,000" in text
            assert "RevB.pdf" in text and "part_list.xlsx" in text
            assert "Sales manager" in text and "15%" in text
            assert '"evidence"' not in text and "## Buyer email" in text
            assert "MYR 74,679.00" in aliyun_server.quote("A")
            assert "15%" not in aliyun_server.quote("B")
            assert "No price available" in aliyun_server.quote("D")
            payload["stream"] = True
            assert (await client.post(path, json=payload)).text.endswith(
                "data: [DONE]\n\n"
            )
            assert (await client.post(path, json={})).status_code == 400

    asyncio.run(check())


def test_invocation_error_details(monkeypatch):
    """Config/dependency errors must surface a diagnosable detail, not be
    redacted to a bare type name (regression for the AgentCore ImportError)."""
    import asyncio

    import httpx

    import aliyun_server
    from src import runtime

    async def check():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=aliyun_server.app),
            base_url="http://test",
        ) as client:
            monkeypatch.setattr(
                runtime,
                "handle",
                lambda payload: (_ for _ in ()).throw(
                    ValueError("boto3 package is required for bedrock mode")
                ),
            )
            r = await client.post("/invocations", json={"message": "x"})
            assert r.status_code == 400
            body = r.json()
            assert body["status"] == "BLOCKED"
            assert body["error"] == "ValueError"
            assert "boto3" in body["detail"]

            monkeypatch.setattr(
                runtime,
                "handle",
                lambda payload: (_ for _ in ()).throw(
                    ImportError("No module named 'openai'")
                ),
            )
            r = await client.post("/invocations", json={"message": "x"})
            body = r.json()
            assert body["error"] == "ImportError"
            assert "openai" in body["detail"]

            # Unsafe errors stay fully redacted (no detail leakage).
            monkeypatch.setattr(
                runtime,
                "handle",
                lambda payload: (_ for _ in ()).throw(RuntimeError("secret-token")),
            )
            r = await client.post("/invocations", json={"message": "x"})
            body = r.json()
            assert body["error"] == "RuntimeError"
            assert "detail" not in body

    asyncio.run(check())


def test_clear_review(monkeypatch):
    import aliyun_server
    from src import runtime

    monkeypatch.setattr(runtime, "RUNTIME_MODE", "offline")
    text = aliyun_server.quote("C")
    assert "Priced subtotal" in text and "Discount" in text
    assert "Valid through" in text and "Ti Gr5" in text and "0.005 mm" in text
    assert "## Buyer email" in text and "```" not in text
    assert "## Buyer email" not in aliyun_server.quote("D")
