# Deployment notes / 部署说明

Two packages are produced in `dist/`. Pick one per console behaviour.
`dist/` 下有两个包，按控制台要求二选一。

| File | When to use |
|---|---|
| `cnc-quotation-agent-aliyun-selfcontained.zip` | Console only asks for a code package + start command (no `pip install` step). Dependencies are already vendored for **Linux x86_64 / Python 3.12**. |
| `cnc-quotation-agent-agentcore.zip` | Console runs `pip install -r requirements.txt` before starting. Version-agnostic. |

## What it serves / 提供的接口

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Quotation review workbench (HTML) |
| GET | `/ping` | Health check, returns `{"status": "Healthy"}` |
| GET | `/healthz` | Health check, returns `{"status": "ok"}` |
| POST | `/invocations` | Agent contract: `{"case": "A"}` → review + reply (self-contained entry also works) |
| POST | `/openai/v1/chat/completions` | OpenAI-compatible chat: last user message `A` / `B` / `C` / `D` (self-contained entry only) |
| POST | `/api/quote` | Workbench API: `{"message":"...","files":[...],"mode":"qwen"}` or `{"case":"C","mode":"qwen"}`; revisions use `{"session_id":"...","supplements":[...]}` |
| GET | `/api/sessions/<id>` | Latest stored revision and history |
| GET | `/api/sessions/<id>/<n>` | Read an earlier revision |

## Start command / 启动命令

Self-contained package, chat console (recommended for AgentCore):

```
python aliyun_server.py
```

Self-contained package, or `pip install` package, workbench + health probes:

```
python app.py
```

Both bind `0.0.0.0` and read the port from `PORT` (default `8080`).
Health check path: `/healthz` (aliyun_server.py) or `/ping` (app.py).

## Required environment variables / 环境变量

| Name | Required | Meaning |
|---|---|---|
| `DASHSCOPE_API_KEY` | yes for `qwen` mode | Alibaba Cloud DashScope key |
| `QWEN_MODEL_ID` | no | Defaults to `qwen-plus` |
| `RUNTIME_MODE` | no | `qwen` when `DASHSCOPE_API_KEY` is set, otherwise `offline`. Set explicitly to override (`qwen`, `bedrock`, `offline`). Never defaults to `bedrock` because `boto3` is intentionally not bundled. |
| `QWEN_TIMEOUT` | no | Model call timeout in seconds, defaults to `30` |
| `PORT` | no | Defaults to `8080` |

Offline mode needs no key. If the key is missing, the workbench hides Qwen and
`/api/quote` with `mode=qwen` returns a blocked error; it never silently
falls back to a different provider.

## Verify after deploy / 部署后自检

```
GET  /healthz                                    -> {"status":"ok"}
GET  /ping                                       -> {"status":"Healthy"}
POST /invocations          {"case":"B"}          -> subtotal 74679.00, 0 model calls
POST /api/quote {"case":"A","mode":"offline"}    -> subtotal 74679.00
POST /api/quote {"case":"C","mode":"qwen"}       -> subtotal 24329.00, 1 model call
POST /api/quote {"case":"C","mode":"offline"} then {"session_id":"...","supplements":["CVR-310\nqty: 800"]}
                                                 -> revision R2, subtotal 65993.00, conflict completed
```

Expected numbers: A and B give `74679.00`; all four files give `24329.00` with
CVR-310 held; the drawing alone returns no subtotal; E gives `43640.00`; F gives
`13425.00` with one engineering review for the clear-anodise finish; confirming
800 pieces at CVR-310 raises the revision-2 subtotal to `65993.00`.

## If the gateway returns 504 / 路由超时

The gateway only returns 504 when the container never answered. Check, in order:

1. Runtime log shows `READY on 0.0.0.0:<port>`. If the port differs from the
   console's service port, change `PORT` (or the console field) to match.
2. Instance state is running, and the probe path is `/healthz` (or `/ping`).
   Both answer before any heavy import, so a probe timeout means the process did
   not start at all — read the stderr for the import traceback.
3. The chat request exceeded 60 s. `QWEN_TIMEOUT` defaults to 30 s and retries
   once, so a blocked egress surfaces as a 502 with the exception name instead
   of a silent 504. Streaming responses send a first byte immediately.

## If the chat returns "Request blocked ..."

The error now carries the cause in parentheses, e.g.
`Request blocked (ValueError (boto3 package is required for bedrock mode))`.
Common causes:

- `boto3 package is required for bedrock mode` — `RUNTIME_MODE=bedrock` was set
  but `boto3` is not installed (it is excluded from this package). On Aliyun use
  `qwen` (set `DASHSCOPE_API_KEY`) or leave `RUNTIME_MODE` unset to fall back to
  `offline`, which needs no provider.
- `DASHSCOPE_API_KEY is not set` — `RUNTIME_MODE=qwen` without a key. Set the
  key, or unset `RUNTIME_MODE` to use `offline`.
- `No module named '<pkg>'` — the runtime image is missing a dependency. The
  self-contained zip vendors all deps; the source-only zip requires
  `pip install -r requirements.txt` to run first.

## Notes / 注意

- Every price is deterministic; the model only extracts from the email.
- Model calls are appended to `logs/model_calls/<date>.jsonl` when the filesystem
  is writable. A read-only filesystem is tolerated and does not break a run.
- Quotations are drafts. Approval is `PENDING` or `NOT_TRIGGERED`; nothing is sent.
- Revision history is stored as JSON under `SESSION_STORE` (default: OS temp
  directory). It is a working record, not an authenticated audit log. The
  stateless chat adapter (`aliyun_server.py`) does not keep sessions.
- The Amazon Bedrock path (`RUNTIME_MODE=bedrock`) is kept in the code but is not
  exercised on this platform.
