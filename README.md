# CNC quotation agent

[中文说明](README.zh-CN.md) · [Decision and acceptance spec](docs/quotation-agent-spec.md)

LangGraph turns a CNC request for quotation (RFQ) into a draft PDF, a buyer email draft and an internal review list. Models extract candidate facts. Python applies versioned rates, calculates prices and routes exceptions to people.

> **Amazon Bedrock is required; this requirement remains unmet.** AWS account verification prevented live Bedrock testing. The Alibaba Cloud AgentCore and Qwen runs are an alternative demonstration, not evidence of Amazon Bedrock inference or Amazon Bedrock AgentCore deployment. The brief encourages, but does not require, Amazon Bedrock AgentCore.

## Deliverables

| Item | Where | Content |
|---|---|---|
| Delivery overview and run instructions | `README.md` (this file) and `README.zh-CN.md` | What is delivered, what is verified, what is not, and how to run every entry point |
| Source code | This repository, branch `main` | 13 modules under `src/`, 8 test files, `samples/`, workbench assets in `web/`, and the build, server and rehearsal entry points |
| Decision and acceptance specification | [`docs/quotation-agent-spec.md`](docs/quotation-agent-spec.md) | Pricing rules, authority boundaries, exception routing, the review-queue contract, acceptance cases and known limits |
| Walkthrough | `user-guide.en.pdf` (English) and `user-guide.pdf` (Chinese), attached to the delivery | A step-by-step guide with screenshots of the running interface, from intake to a revision |
| Deployment packages | `cnc-quotation-agent-agentcore.zip` and `cnc-quotation-agent-aliyun-selfcontained.zip`, attached | Source-only bundle, and the same code with Linux x86_64 dependencies; both are rebuilt by `build_aliyun.py` and contain no credentials, tests or documents |

The recorded video was not produced in the time available. The illustrated walkthrough stands in for it and demonstrates the same flow against the local workbench. Nothing claimed there goes beyond the evidence tables below.

## AWS design and Alibaba Cloud counterparts

These are functional comparisons, not interchangeable APIs. The last column distinguishes observed runs from design options.

| AWS design | Alibaba Cloud counterpart or approach | What was actually exercised |
|---|---|---|
| Amazon Bedrock Converse | Model Studio (DashScope) / Qwen | `src/llm.py` supports both providers. Live Qwen calls were observed; the Bedrock adapter was tested with simulated responses only. |
| AgentCore Runtime | Alibaba Cloud AgentCore custom code | There are deployment and hosted Chat Completions result records for samples A and C. The repository does not retain the raw hosted responses, runtime mode or `usage`, so this supports hosted chat invocation only, not a separate claim of live cloud Qwen extraction. Hosted V4 attachment transfer and Dashboard revisions remain unverified. |
| AgentCore Gateway | AgentCore tool management / MCP | Neither gateway is used. `src/pricing.py` runs in-process and owns the rates. |
| AgentCore Memory | AgentCore memory | Neither managed memory service is used. The Dashboard keeps local JSON revisions; the chat adapter reads only the last message. |
| AgentCore Identity | RAM roles and service permissions | Resource access is distinct from approval authority. No delegated sign-off is implemented. |
| AgentCore Observability / CloudWatch | AgentCore runtime logs / Simple Log Service (SLS) | Application usage records and Alibaba runtime logs are available. No managed end-to-end tracing integration is claimed. |
| AgentCore Code Interpreter | Isolated code execution | Not used. The pricing algorithm is reviewed Python, not model-generated code. |
| AgentCore Browser | Browser automation | Not used. The workflow reads supplied documents, not supplier websites. |

The Alibaba self-contained bundle omits `boto3`. For AWS acceptance, use the full environment below and retain AWS request IDs for the email and four-file runs. Compare extracted fields, holds and prices, not just totals.

## V4 request intake

Run `python -m uvicorn src.webapp:app --host 127.0.0.1 --port 8080 --lifespan off` from the project environment. Open http://127.0.0.1:8080. Choose Offline first. Try `Please quote 600 pcs BRK-200, AL6061, 0.40 kg, 6 min, ±0.10 mm, anodised.` or attach TXT, EML, CSV, XLSX, PPTX or digital PDF. Review only skips prices and drafts. Explicit examples remain optional. See the [V4 input limits](docs/quotation-agent-spec.md#v4-intake--acceptance-and-limits).

`POST /api/quote`: `{"message":"Check for conflicts only", "files":[{"name":"parts.csv","data":"<base64>"}], "mode":"offline", "review_only":true}`. The message is classified before any work: `CREATE_QUOTE`, `REVIEW_RFQ`, `CLARIFY`, `OUT_OF_SCOPE` or `UNAUTHORIZED`. English and Chinese are supported. A request to approve, override a rate or send an offer is refused, not executed. `/invocations` takes the same request without mode (server-selected). Alibaba `python aliyun_server.py` serves a stateless chat adapter, not the Dashboard; it reads only the last message. Send plain text, or content blocks of type `file` with `file.filename` and inline `file.file_data` if supported by the client. No remote URL fetching. V4 live Qwen extraction and the local Dashboard revision flow are verified; hosted upload transport is still unverified. Use authorized data only; keep demo endpoints private.

### Revisions

A first run returns a `session_id` and revision `R1`. To submit corrected or missing facts, post only `{"mode":"offline","session_id":"...","supplements":["CVR-310\nqty: 800"]}`. Each batch creates one new revision (`R2`, `R3`, ...) with a new quote number suffix. Issues that disappear are reported as `COMPLETED` with the revision that resolved them. Duplicate, empty or non-evidential supplements are rejected and create no revision. Only the latest revision is editable; earlier revisions stay readable at `GET /api/sessions/<session_id>` (latest) and `GET /api/sessions/<session_id>/<n>`. Set `SESSION_STORE` to choose the local JSON directory. `server.py` defaults to `outputs/sessions`; direct Uvicorn startup uses the OS temporary directory. Supplements are evidence, not authorization: they cannot approve a discount or release a held line that still lacks data. Verified live: adding `CVR-310 qty: 800` moves case C from MYR 24,329.00 at R1 to MYR 65,993.00 at R2 and marks the quantity conflict completed.

`rehearse.py` runs packaged cases through `offline`, `bedrock` or `agentcore`. The rehearsal CLI uses packaged samples; V4 also supports custom submissions. Local HTTP verified; AWS deployment pending. A live Alibaba Cloud DashScope (Qwen) path is also wired and verified.

## Status

| Area | State |
|---|---|
| Four-format parsing (txt / xlsx / pptx / pdf) | Verified |
| Deterministic pricing engine (Decimal, 2 dp) | Verified |
| Cross-document conflict detection and holds | Verified |
| Quote PDF / reply email / internal review list | Verified |
| Unit and integration tests | 103 tests and 16 subtests pass (`python -m pytest -q`; includes simulated provider responses) |
| V4 free-text and attachment intake, intent guard | Verified locally (English and Chinese; unauthorized requests refused) |
| Multi-turn revisions (`R1` → `R2` → …) with supplemental evidence | Verified locally (offline; Qwen revision path unit-tested) |
| Revision history retrieval (`/api/sessions/...`) and completed-issue tracking | Verified locally |
| Live Qwen invocation (Alibaba Cloud DashScope) | Verified locally with live calls; A/C request IDs, tokens and latency are listed below |
| Alibaba Cloud AgentCore custom-code deployment | Deployment and hosted Chat Completions A/C result records exist; raw hosted responses and `usage` are not archived |
| Live Bedrock invocation | Not verified - AWS account suspended |
| Amazon Bedrock AgentCore deployment | Not deployed - same cause |
| Unified model-call logging (`logs/model_calls/*.jsonl`) | Verified |

Nothing is mocked to look like a live capability. The gap is stated here, in the
specification and in the walkthrough.

## Acceptance evidence and record boundaries

### Local live Qwen extraction (reviewable)

Both runs used `provider=qwen` and `model=qwen-plus`, with one real DashScope call each. No API key is included here.

| Run | UTC time | Business result | Model usage and request evidence |
|---|---|---|---|
| A: email only | 2026-12-12 12:57:35 | **MYR 74,679.00**; 3 priced, 2 held | 513 tokens (453 input / 60 output), 2,117 ms; `chatcmpl-174968b4-1972-9507-83d3-e6e66a52a3ec` |
| C: all four files | 2026-12-12 12:57:53 | **MYR 24,329.00**; 2 priced, 3 held, including the CVR-310 quantity conflict | 513 tokens (453 input / 60 output), 2,556 ms; `chatcmpl-ba008795-3d3f-9282-b19c-fe4f6dfd9e0b` |

The local artifacts are `outputs/qwen-c0111e73/review.json` and `outputs/qwen-2e4b7e19/review.json`; call details are also in `logs/model_calls/*.jsonl`. These prove **local live model extraction plus deterministic pricing**, not hosted requests.

### Alibaba Cloud AgentCore hosted record

- There are project records of a custom-code deployment and hosted Chat Completions results for samples A and C. This supports the statement that the same workflow was hosted and its remote chat entry was invoked.
- The repository does not retain the raw hosted responses, runtime mode, `usage` or hosted request IDs. Therefore **live cloud Qwen extraction is not claimed as independently accepted**, and the local A/C totals and usage above are not copied into the cloud record.
- Hosted V4 attachment transfer and Dashboard multi-turn revisions remain unverified. Amazon Bedrock and Amazon Bedrock AgentCore also remain unverified.
- Minimum evidence needed to close the hosted Qwen gap: raw hosted A/C responses showing `mode=qwen`, non-empty `usage`, subtotal and hold reasons, plus a redacted application identifier and invocation timestamp.

## Run (PowerShell, from the project root)

Tested with Python 3.14. For a fresh checkout:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
```

The included sample files are screenshot reconstructions, not original downloads. `python make_samples.py` in the environment rebuilds the examples. Do not overwrite edited examples.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m src.main --mode offline samples/rfq_email.txt
& $py -m src.main --mode offline samples/part_list.xlsx samples/part_spec.pptx
& $py -m src.main --mode offline
& $py -m src.main --mode offline samples/drawing_CVR-310_RevB.pdf
```

Expect MYR 74,679.00 for either of the first two runs. With no file arguments the CLI processes all four files: the drawing contradicts the quantity, leaving MYR 24,329.00 priced. The drawing alone lacks cycle time, so no subtotal is shown. Each run has its own `outputs/` folder. Inspect `quote.pdf`, `reply.txt` and internal `review.json` (issues, evidence, trace and inference usage). Never send the internal review to a buyer.

## Review UI

Start the local evidence-first review workbench:

```powershell
.\.venv\Scripts\python.exe server.py
```

Open `http://localhost:8080`. Paste an RFQ, attach files or load editable examples A–F. Run offline first, or select a configured provider. E is a clean repeat-order email; F is a complete single-part drawing that prices, in contrast to D. Expand any part line to inspect its deterministic cost build and source evidence. Selecting a line also filters the review queue to that part, with RFQ-wide items kept separately and **All reviews** restoring the full list. The workbench also renders the exception queue, customer reply, generated PDF and model-call trace. A review item can be added to a supplement batch; reanalysis produces the next revision and marks cleared issues as completed at that revision. The header keeps `R1 / R2` navigation and a details dialog shows the request and supplement history. It shares the LangGraph workflow with the CLI; no pricing logic lives in the browser. The original AgentCore `/ping` and `/invocations` routes remain available.

## Pricing and review

The net unit price is `unit cost / 0.75 × (1 − volume discount)`, rounded half up to MYR 0.01. The 25% target is gross margin before discounts. Discounts per line are 5% from 500 units and 8% from 1,000. BRK-100 costs `0.40 × 18 + 6 × 2 + 1.50 + 250 / 500 = 21.20` per unit. Missing quantity, conflicting specifications or absent rates hold the affected line; ambiguous finishes go to engineering review. A priced subtotal of at least MYR 50,000 or an extra discount request triggers manager review, not approval. See the [pricing rules](docs/quotation-agent-spec.md).

## Live Bedrock acceptance

Use the full environment (the Alibaba bundle omits `boto3`) and an authorized AWS profile with permission to invoke the selected Converse-compatible model. Configure `AWS_REGION` and `BEDROCK_MODEL_ID` for a supported model or inference profile. Use fictional data only: these commands send the email to AWS and may incur charges.

```powershell
$env:AWS_REGION = 'ap-southeast-1' # example; confirm model availability
$env:BEDROCK_MODEL_ID = Read-Host 'Available model or inference profile ID'
.\.venv\Scripts\python.exe -m src.main --mode bedrock samples/rfq_email.txt
.\.venv\Scripts\python.exe -m src.main --mode bedrock
```

Verify one live invocation and inspect `usage` for model, region, request ID, latency and token counts. Use the actual [regional rates](https://aws.amazon.com/bedrock/pricing/) for an inference estimate. Missing configuration, model failure or disagreement with the sample grammar blocks the run; no offline fallback. A structured-only run does not call Bedrock even in this mode.

## Live Qwen acceptance (Alibaba Cloud DashScope)

A real model path that works without AWS. Put your key in `.env` (gitignored; copy from `.env.example`):

```
DASHSCOPE_API_KEY=sk-your-key
QWEN_MODEL_ID=qwen-plus
```

The base URL is fixed in `src/llm.py`. Then run. The CLI auto-loads `.env` via `src/env.py`:

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m src.main --mode qwen samples/rfq_email.txt
& $py -m src.main --mode qwen   # all four files
```

Expect the same numbers as offline (MYR 74,679.00 email-only; MYR 24,329.00 across all four files with CVR-310 held) because the model only extracts unstructured facts from the email and the pricing engine is unchanged. Every call is appended to `logs/model_calls/<date>.jsonl` with provider, model, endpoint, latency and token counts. API keys are never written to the log. If `DASHSCOPE_API_KEY` is missing the run blocks with an error and writes no quote. A structured-only run (no `.txt`) does not call the model even in this mode.

## Architecture and limits

`src/main.py`: extract → reconcile/validate → price eligible lines (or skip) → review → render. `src/intake.py` validates the public request and applies revision policy; `src/text_intake.py` classifies operator intent and extracts free text; `src/sessions.py` persists revisions. `src/inputs.py` uses native document readers and a narrow numbered-email grammar. The sample CLI checks model-extracted part IDs, discount and delivery against the numbered email. For V4 free text, a live model can also extract manufacturing fields; the application checks them against source passages. `src/pricing.py` computes Decimal traces. `src/render.py` renders drafts from one snapshot. No network calls in offline mode.

Scope: supplied layouts only, first workbook sheet, slide and PDF page, no OCR or guarantee for arbitrary email layouts. A schema or parsing error can stop the whole batch. Any explicit extra discount request is routed for review. Approval is a pending assignment, not a signed decision. Revision history is a local working record, not an authenticated audit log. There is no authenticated approval UI, outbound delivery or AWS AgentCore deployment.
