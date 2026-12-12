# AgentCore backend Implementation Plan

**Goal:** Build a frontend-independent AgentCore ZIP.

**Architecture:** An isolated ASGI entry point calls src.runtime.handle with a packaged case. Keep server.py and web/ untouched.

**Tech Stack:** Python 3.12, uvicorn, uv, Linux x86_64.

## Global Constraints
No credentials, frontend, uploads, or paid calls. Port 8080.

- [ ] Exercise GET /healthz and POST /openai/v1/chat/completions in tests/test_aliyun.py with offline C, invalid text and SSE; run `python -m pytest tests/test_aliyun.py` before and after adding aliyun_server.py.
- [ ] Run `python build_aliyun.py` to resolve Linux wheels and add explicit source/sample names. Verify CRC, native architecture, and exclusions. Run `python -m pytest -q`.
