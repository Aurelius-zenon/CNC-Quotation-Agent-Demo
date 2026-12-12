# CNC quotation agent

[Rehearsal and deployment runbook](docs/aws-runbook.md) · `rehearse.py` adds offline, bedrock and agentcore paths. Hosted entry point: packaged samples only. Local HTTP verified; AWS deployment pending. A live Alibaba Cloud DashScope (Qwen) path is also wired and verified.

A local LangGraph CLI with three explicit execution modes. **Offline and live Qwen verified; live Bedrock and AgentCore deployment not verified (AWS account suspended).** No model sets prices. See [decision and acceptance spec](docs/quotation-agent-spec.md) for rule IDs, margin assumptions, AgentCore trade-offs, region and costing. Chinese version: [README.zh-CN.md](README.zh-CN.md).

## Status

| Area | State |
|---|---|
| Four-format parsing (txt / xlsx / pptx / pdf) | Verified |
| Deterministic pricing engine (Decimal, 2 dp) | Verified |
| Cross-document conflict detection and holds | Verified |
| Quote PDF / reply email / internal review list | Verified |
| Unit and integration tests | 36 passing (including simulated Bedrock and Qwen responses) |
| Live Qwen invocation (Alibaba Cloud DashScope) | Verified - real model calls, masked-key call log |
| Live Bedrock invocation | Not verified - AWS account suspended |
| AgentCore (Runtime / Gateway / Memory) deployment | Not deployed - same cause |
| Unified model-call logging (`logs/model_calls/*.jsonl`) | Verified |

Nothing is mocked to look like a live capability. The gap is stated here and in
the video.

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

## Live Bedrock acceptance

Use an authorized AWS profile with permission to invoke the selected Converse-compatible model. Configure `AWS_REGION` and `BEDROCK_MODEL_ID` for a supported model or inference profile. Use fictional data only: this command sends the email to AWS and may incur charges.

```powershell
$env:AWS_REGION = 'ap-southeast-1' # example; confirm model availability
$env:BEDROCK_MODEL_ID = Read-Host 'Available model or inference profile ID'
.\.venv\Scripts\python.exe -m src.main --mode bedrock samples/rfq_email.txt
```

Verify one live invocation and inspect `usage` for model, region, request ID, latency and token counts. Use the actual [regional rates](https://aws.amazon.com/bedrock/pricing/) for an inference estimate. Missing configuration, model failure or disagreement with the sample grammar blocks the run; no offline fallback. A structured-only run does not call Bedrock even in this mode.

## Live Qwen acceptance (Alibaba Cloud DashScope)

A real model path that works without AWS. Put your key in `.env` (gitignored; copy from `.env.example`):

```
DASHSCOPE_API_KEY=sk-your-key
QWEN_MODEL_ID=qwen-plus
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
```

Then run. The CLI auto-loads `.env` via `src/env.py`:

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m src.main --mode qwen samples/rfq_email.txt
& $py -m src.main --mode qwen   # all four files
```

Expect the same numbers as offline (MYR 74,679.00 email-only; MYR 24,329.00 across all four files with CVR-310 held) because the model only extracts unstructured facts from the email and the pricing engine is unchanged. Every call is appended to `logs/model_calls/<date>.jsonl` with provider, model, endpoint, latency, token counts and a **masked** key (`first4…last2`) — the full key is never logged. If `DASHSCOPE_API_KEY` is missing the run blocks with an error and writes no quote. A structured-only run (no `.txt`) does not call the model even in this mode.

## Architecture and limits

`src/main.py`: extract → reconcile/validate → price eligible lines (or skip) → review → render. `src/inputs.py` uses native document readers and a narrow numbered-email grammar. Live inference extracts ordered part identifiers, the requested discount and delivery sentence, checked against the source. Numeric manufacturing inputs come from deterministic parsing in both modes. `src/pricing.py` computes Decimal traces. `src/render.py` renders drafts from one snapshot. No network calls in offline mode.

Scope: supplied layouts only, first workbook sheet, slide and PDF page, no OCR or arbitrary free-form email support. A schema or parsing error can stop the whole batch. Any explicit extra discount request is routed for review. Approval is a pending assignment, not a signed decision. No authenticated approval UI, revision history, outbound delivery or AgentCore services are deployed.
