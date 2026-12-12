# Rehearsal and AWS acceptance — PowerShell

**Current evidence:** local CLI, a local HTTP smoke test, simulated Bedrock and Runtime responses, SDK request shape and a locally built ARM64 ZIP. No AWS service call, role, hosted deployment, remote log or cost has been verified by these checks. The scripts do not provision IAM or the bucket. Use only authorized accounts and the fictional samples. Live requests and infrastructure can incur charges.

## 1. Offline recording or baseline

From the repository root, after installing requirements:

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m pytest -q
'A','B','C','D' | ForEach-Object { & $py rehearse.py offline $_ }
```

Each successful rehearsal creates a new `outputs/<path>-<case>-…` containing `quote.pdf`, `reply.txt`, `review.json` and `execution.json`. Compare the same quote ID across files; do not mix runs. The base `src.main` CLI accepts arbitrary local paths but does not add `execution.json`.

| Case | Packaged input | MYR priced subtotal | Live Converse calls expected |
|---|---|---:|---:|
| A | Email | 74,679.00 | 1 |
| B | Excel and slide | 74,679.00 | 0 |
| C | All four | 24,329.00 | 1 |
| D | Drawing only | null, not zero | 0 |

Local HTTP check, no AWS needed for B. Do not invoke A or C on this server without approval for a real model call. Stop with Ctrl+C.

```powershell
& $py -m uvicorn src.runtime:app --host 127.0.0.1 --port 8080 --lifespan off
# in a second terminal
Invoke-RestMethod http://127.0.0.1:8080/ping
$r = Invoke-RestMethod http://127.0.0.1:8080/invocations -Method Post -ContentType application/json -Body '{"case":"B"}'
$r.review.subtotal
```

## 2. Bedrock available, Runtime unavailable

Use a locally configured, authorized AWS profile. Confirm the actual region supports the model or inference profile, Converse, and model access. The caller needs permission to invoke the model and any required profile destinations. Check current pricing and processing regions first. No AWS server is needed.

```powershell
$env:AWS_REGION = Read-Host 'Supported region'
$env:BEDROCK_MODEL_ID = Read-Host 'Converse model or inference profile ID'
& $py rehearse.py bedrock A
```

Require one successful invocation, request ID, token usage, correct subtotal and approval reasons. Then run B and C by replacing A. Rejection, truncated JSON or disagreement with the submitted email must stop the run. Do not silently change modes. If enabled, compare Bedrock metrics/logs to the region, model and UTC interval. Metrics alone do not prove a particular quote. Never display login material, full account details or raw customer data.

Optional: before running, set `INPUT_USD_PER_M` and `OUTPUT_USD_PER_M` to the current USD rates per million tokens for the exact model and region. `inference_only_usd` is a simple input/output estimate, not a bill or total hosted cost. Record rate date and [source](https://aws.amazon.com/bedrock/pricing/). Retry charges, additional pricing tiers, hosting, storage and logging are not counted.

## 3. Bedrock and AgentCore Runtime available

Target: managed Python 3.12 ARM64 direct code deployment via S3, HTTP on 8080, IAM invocation, PUBLIC network mode (not a private VPC deployment). Review this network choice with the sandbox owner. The remote API accepts only `{"case":"A"}` through D, not uploads. It reads the four reconstructed samples packaged at build time. Package changes require a new deployment. `review.mode` records extractor mode; `execution.path` distinguishes hosted from local runs.

Install `uv` on PATH for packaging. Build uses the package index, not AWS; inspect the ZIP before relying on it. The create command rebuilds from the current tree. Confirm direct code deployment, package size limits, model and region availability before creating resources.

```powershell
& $py deploy.py build
```

Obtain a private same-region S3 bucket and an execution role trusted by AgentCore Runtime. Ask the administrator to scope the runtime role to the code object, required service logging/identity operations and Bedrock invocation. The deployer needs object upload, role passing and create/get runtime permissions; the client needs runtime invocation. Never put keys in the ZIP. Use a unique runtime name starting with a letter. Keep the region and model variables from step 2.

```powershell
$env:RUNTIME_BUCKET = Read-Host 'Bucket name only'
$env:RUNTIME_ROLE_ARN = Read-Host 'Runtime execution role ARN'
$env:RUNTIME_NAME = Read-Host 'New runtime name e.g. quotation_demo_01'
# Only with permission: uploads to S3 and creates a NEW runtime. Not an update.
& $py deploy.py create
$env:RUNTIME_ID = Read-Host 'agentRuntimeId from create'
& $py deploy.py status
# Wait for READY. If FAILED, inspect failureReason before retrying.
$env:RUNTIME_ARN = Read-Host 'agentRuntimeArn from create'
& $py rehearse.py agentcore B
& $py rehearse.py agentcore A
& $py rehearse.py agentcore C
```

**Evidence gate:** B isolates remote execution without inference. A and C must also have a separate Bedrock request ID and token counts. Show the selected region, Runtime READY/version and matching execution interval in the console; confirm output amounts and issue codes. Capture logs only if available. Do not claim managed tracing from local JSON. If Runtime fails, record step 2 as local graph + live inference. If both fail, use step 1 and disclose the unmet Bedrock requirement. After recording, ask the resource owner to remove only this demo runtime and uploaded object and review charges, including failed deployments.
