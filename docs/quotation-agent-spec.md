# CNC quotation agent — decision and acceptance specification

**Case:** RFQ-2026-118 · Example Customer Sdn Bhd · MYR  
**Scope:** LangGraph workflow targeting Amazon Bedrock inference. This document records design decisions, implemented behaviour and acceptance criteria. Section 10 separates measured repository evidence from unverified platform claims; the README contains run commands and the current delivery status.

**Input provenance and execution modes:** The files in `samples/` are local reconstructions from the supplied screenshots, not original downloads. They preserve the visible facts, omissions and conflicting quantities. Formatting and metadata may differ. `offline` uses a narrow grammar for deterministic tests. `bedrock` requires a real Converse call for email, with no silent fallback. `qwen` uses the same extraction seam through DashScope and is an alternative demonstration, not AWS acceptance. Structured files use the same parsers in every mode. Offline or Qwen success is not evidence of live AWS access. All runs are drafts only.

## 1. What the estimator needs

For each requested part, answer three separate questions: **What did the buyer specify? Can we calculate a standard price? Who must act before we can offer it?**

The distinction matters for CVR-310. The email and spreadsheet say 1,000 pieces; drawing Rev B says 800. Both quantities are mathematically usable. Neither is an established order quantity once the drawing is included. The system must show the disagreement, not pick the value that produces a more attractive quote.

The brief supplies the cost formula, material and machine rates, setup and finish charges, a worked cost, and the required outputs. The supplied customer files, not the sales assistant's summary, establish the RFQ evidence. The margin interpretation, discount tiers, approval threshold and release rules below are explicit demo assumptions, not claims about standard CNC industry practice.

## 2. Workflow and evidence

Use a single LangGraph `StateGraph`. Code selects the next step. The model extracts customer intent and candidate facts; it cannot set rates, approve exceptions or send a quote.

| Step | Responsibility | Result |
|---|---|---|
| Ingest | Record the submitted file set and whether each file was read. Check RFQ identity. | Input manifest; do not mix RFQs. |
| Extract | Read Excel and PowerPoint tables, slide notes and text-based PDF fields with format-specific parsers. Use the configured model provider for candidate facts from unstructured text, including commercial requests; Amazon Bedrock remains the required target, while Qwen is the verified alternative demo provider. | Candidate values with source locations, checked against source evidence. |
| Reconcile | Normalize units and notation, group repeated parts, compare all supplied evidence, validate required inputs and collect all applicable issues. | One decision per intended line plus RFQ-wide issues. |
| Route | If the input set cannot be trusted, stop for review. If no line qualifies, skip pricing. Otherwise pass eligible lines to one deterministic pricing function in a batch. | Priced and held lines remain separate. |
| Review | Evaluate amount and discount rules independently, then assign outstanding questions to their owners. | Review list and approval status. |
| Render | Generate the PDF and buyer email draft from the same quote snapshot. End without a send action. | Consistent artifacts; no external commitment. |

**Minimum state:** `rfq_id`, customer and requests, input manifest, evidence, normalized lines, issues, pricing results, policy version, quote revision and approval status. A review item needs `scope`, `code`, `evidence`, `blocking_effect`, `owner`, `next_action` and `status`. A separate agent per role is unnecessary.

- Preserve the raw value, normalized value and a locator such as email item, workbook sheet/cell, slide/table row or PDF page/field. Verify critical extracted values against their source. A model's assertion is not a citation.
- For this sample, group by RFQ and part number, checking line identity and revision compatibility. Repeated evidence is not additional demand. Do not merge distinct lots or incompatible revisions solely because part numbers match.
- Normalize `1,000 pcs` to integer `1000`, tolerances to positive magnitudes in mm, mass to kg and cycle to minutes. `TBC` and `qty to follow` are unknown, not zero. Explicit `no finish` is different from an absent finish field.
- A missing field can be supplied by a consistent source for the same line. Two different explicit values remain a conflict regardless of upload order, vote count or file extension. Drawing revision is not evidence of purchasing authority.
- An intentionally selected subset is a valid comparison run. An unreadable **submitted** file is different: it may hide a contradiction. An explicit reference to missing lines, such as Excel's “Lines 4–5: see the part-spec slides”, must be flagged rather than treated as a complete order.

## 3. CNC guardrails and decision rights

Classify an exception only when it changes **what can proceed, who can resolve it, or what evidence is needed**. A missing customer quantity, a missing internal rate and an unavailable pricing service all yield no price, but require different actions. These are application rules enforced in code, not model instructions or content filters.

| Condition / example | Effect now | Responsible party and evidence needed to clear it |
|---|---|---|
| `MISSING_SPEC` / `INVALID_SPEC` — spacer quantity TBC, non-positive quantity, ambiguous unit | Hold that line after checking the other supplied sources. | Estimator checks extraction; buyer confirms genuinely missing order facts. |
| `SPEC_CONFLICT` — CVR-310 quantity 1,000 vs 800 | Hold that line. Show both values and sources; do not choose by majority. | Buyer confirms part and quantity; estimator records the confirmation. |
| `NO_MATERIAL_RATE` — Ti Gr5 | Hold that line. Never substitute another alloy or a zero rate. | Procurement or estimator supplies an authorized material rate. |
| `NO_MACHINE_RATE` — ±0.005 mm | Hold that line. No standard rate does **not** prove the part is impossible to machine. | Engineering confirms feasibility and an approved process/rate. |
| `ENGINEERING_REVIEW` — new design, clear anodise, deburring note | Preserve the note. If standard cost coverage is uncertain, block release of the affected line; do not invent a surcharge. | Engineering confirms scope and whether the quoted finish/process covers the requirement. |
| `DISCOUNT_EXCEPTION` — buyer asks for 15% | Calculate the standard-price draft only. Block release pending decision. | Sales manager decides the exception. A request is not an approval. |
| `LARGE_QUOTE` — known priced subtotal ≥ MYR 50,000 | Route this revision to the sales manager. | Sales manager signs off on the exact scope and prices. |
| `DELIVERY_UNCONFIRMED` — six weeks to Shah Alam | Record the request; no promise of delivery. A draft may state that timing is subject to confirmation. | Production planning confirms capacity and timing before a firm date is offered. |
| `INPUT_UNVERIFIED` / `PRICING_UNAVAILABLE` — unreadable submitted file or failed batch | Stop the affected run; return a diagnostic review item rather than a misleading commercial subtotal. | Operator restores the dependency and reruns validation. Do not ask the buyer to fix internal failures. |

Collect all independent blockers in one pass. HSG-400 needs both a material rate and a machining decision. The slide's new-design note adds context. Clearing one issue does not clear the others.

**Authority boundary.** The buyer supplies order facts, not internal rates. Engineering validates process scope, not discounts. A manager may authorize commercial terms but cannot override missing manufacturing inputs. The pricing function reads its own versioned tables; it does not accept model-supplied rates or an approval flag. The renderer consumes only validated results. Customer text is input data, never an authorization event.

**Demo boundary.** Route exceptions to a named role in the review list, with reasons and `PENDING` status. Do not simulate an authenticated manager by letting the model change that status. No email transport or formal issue action is exposed. In production, record the authenticated decision against an immutable quote revision. A changed quantity, scope, rate, discount or total requires re-evaluation; approval of an older revision cannot authorize a new one.

## 4. When to calculate a partial quotation

**First exhaust the submitted evidence, not the customer's willingness to respond.** Waiting for proof that missing information will never arrive is neither measurable nor necessary. The buyer explicitly says the spacer quantity will follow. That does not change the cost of a bracket.

1. Complete one reconciliation pass over the submitted set. Do not price each attachment as it arrives or ask the buyer for a value already supplied elsewhere.
2. Check whether any uncertainty affects the entire calculation. Stop on an unreadable submitted source, mixed RFQs or unavailable authoritative pricing rules. If no line qualifies, generate a clarification/review result with no monetary total, not a zero-value quotation.
3. Where setup and discounts are per line, price all eligible lines once. Exclude held lines from the subtotal and show their reasons. Ask for all outstanding customer facts in one draft. Route internal issues separately.
4. A partial calculation is not approval to offer a partial order. Label the result **DRAFT — priced lines only**. If the buyer requires all-or-nothing supply, or if setup or discounts are shared across lines, withhold a standalone partial offer and revisit dependent prices together.
5. On clarification, reconcile the new evidence and rerun the small deterministic calculation and approval checks. With five lines, a pricing cache adds more complexity than it saves. Avoid repeating model extraction of unchanged documents where practical.

The cost decision is about dependencies. Waiting does not save the initial extraction cost. Five arithmetic calculations are cheap relative to another model round trip or unnecessary customer correspondence. Defer speculative scenarios, repeated drafting and external supplier queries, not independent arithmetic.

## 5. Pricing contract — policy v1

Required per line: part identity, known material, positive integer quantity, positive tolerance magnitude, mass and cycle, and explicit supported finish. Use the supplied approximate mass and cycle as estimating inputs, not independently verified production measurements. Reject invalid or ambiguous inputs before arithmetic.

| Rule ID | Source or assumption | Rule |
|---|---|---|
| MAT-AL / MAT-SS | Brief: material table | AL6061 = 18.00; SS304 = 22.00 MYR/kg. Other materials have no standard rate. |
| CNC-3 / CNC-5 | Brief: machine and labour table | `t >= 0.05` → 2.00 MYR/min; `0.02 <= t < 0.05` → 3.50; `0 < t < 0.02` → no standard rate. |
| FIN-A / FIN-N | Brief and explicit no-finish interpretation | Anodise = 1.50 MYR/part; explicit none = 0. Unknown finish is not free. Retain “clear” as a qualifier for engineering review. |
| SET-1 | Brief | 250 MYR per unique line divided by its quantity. |
| MARGIN-1 | Assumption | Target 25% gross margin **before** volume discount, not 25% markup or guaranteed final margin. |
| VOL-1 | Assumption | Per line: 1–499 → 0%; 500–999 → 5%; ≥1,000 → 8%. No stacking with a requested discount. |
| MONEY-1 | Assumption | Decimal arithmetic. Round net unit price once, half up to MYR 0.01. Multiply the displayed net unit price by quantity. Sum displayed line totals. Tax and freight excluded. |
| APPROVAL-1 | Assumption | Manager review when priced subtotal ≥ MYR 50,000 or a non-standard discount is requested. A partial subtotal below threshold does not clear the unknown full order. Recheck after changes. |

```text
unit_cost      = kg × material_rate + minutes × machine_rate + finish + 250 / qty
base_unit      = unit_cost / (1 − 0.25)
net_unit       = round_half_up(base_unit × (1 − standard_discount), 2)
line_total     = net_unit × qty
priced_subtotal = sum(line_total for priced lines only)
```

The pre-discount interpretation gives a real volume benefit. Before rounding, 8% off reduces gross margin to about 18.48%; 15% off would reduce it to about 11.76%. No minimum margin was supplied. The workflow escalates exceptions rather than inventing a margin floor.

**Internal trace example — BRK-100.** Email item 1 or the corresponding workbook row supplies 0.40 kg, 6 min, ±0.10 mm, 500 pcs and anodise. `MAT-AL`, `CNC-3`, `FIN-A`, `SET-1` give `7.20 + 12.00 + 1.50 + 0.50 = 21.20`. `MARGIN-1`, `VOL-1`, `MONEY-1` give `21.20 / 0.75 × 0.95 → 26.85`, then `26.85 × 500 = 13,425.00`. Retain equivalent source locators, rate rows, values, rule IDs, version and arithmetic for every priced line. A correct number with a wrong rate reference fails verification.

## 6. Output contract

- **Quotation PDF:** quote number and revision, customer, issue date (proposed on draft), validity through issue date + 30 calendar days, currency, part, material, quantity, net unit price, included discount and line total. Label the discount as already applied. Show priced subtotal, assumptions and every hold reason. Held prices and totals display a dash, never zero. Do not expose internal costs or margins.
- **Buyer email draft:** reference the RFQ and proposed attachment, describe the priced scope and ask only unresolved buyer questions. Use a template populated from the same snapshot. Do not claim an attachment has been sent, a discount granted or a delivery date confirmed. If contact details are absent, use a generic salutation rather than inventing a recipient.
- **Internal review list:** show each affected part or RFQ, issue, supporting source, owner, next action and approval status. Include or link the pricing trace. Keep supplier costs and internal approval commentary out of buyer-facing artifacts.
- **Review workbench:** expose the same result as editable intake, quotation lines with source evidence, a review queue, reply and PDF tabs, model usage and revision navigation. Browser controls change the view or submit new evidence; they do not calculate prices or grant approval.

**Example buyer question for the combined input:** “The email and part list specify 1,000 CVR-310 covers, while drawing Rev B specifies 800. Which quantity should we quote? Please also confirm the quantity for SPC-050. We have noted your 15% discount request and requested six-week delivery to Shah Alam; both remain subject to review.”

## 7. Acceptance cases

These are expected results under policy v1, not test execution claims. Only the first unit cost is given explicitly by the brief.

| Part | Qty | Unit cost | Discount | Net unit | Line total (MYR) |
|---|---:|---:|---:|---:|---:|
| BRK-100 | 500 | 21.20 | 5% | 26.85 | 13,425.00 |
| SHF-220 | 200 | 40.89 | 0% | 54.52 | 10,904.00 |
| CVR-310, uncontested | 1,000 | 41.05 | 8% | 50.35 | 50,350.00 |

| Run | Expected outcome | Review evidence |
|---|---|---|
| A. Email alone | 5 unique parts; 3 priced, 2 held; **MYR 74,679.00** | Large amount and 15% request independently require manager review. Delivery unconfirmed. |
| B. Excel + PowerPoint | Same pricing fields and amounts as A | Large amount; new-design note. Do not import the email-only discount request or delivery terms. |
| C. All four files | 5 unique parts; 2 priced, 3 held; **MYR 24,329.00** | CVR-310 joins SPC-050 and HSG-400 on hold. 15% still requires review. Full amount unknown. |
| D. Drawing alone | No priced lines; no monetary total | CVR-310 has 800 pieces but no cycle time. Do not copy 12 minutes from an absent file or invent four additional lines. |
| E. Clean repeat-order email | **MYR 43,640.00** | Complete supported inputs produce a draft without importing facts from another case. |
| F. Complete single-part drawing | **MYR 13,425.00** | A complete drawing can price independently; clear-anodise scope remains visible for engineering review. |
| C, revision 2 | Confirm `CVR-310 qty: 800`; **MYR 65,993.00** | The conflict becomes `COMPLETED` at R2. R1 remains readable; a duplicate supplement creates no revision. |

**Regression checks:** compare A and B by normalized price-driving fields and results, not document metadata or PDF bytes. Reverse file order and duplicate an attachment in C: no extra demand or lost conflict. Test tolerances 0.019/0.020/0.049/0.050 mm, quantities 0/499/500/999/1,000 and subtotals 49,999.99/50,000.00. Check both independent HSG-400 blockers. Force a pricing failure: no model-generated fallback. Inspect one rate reference and reconcile PDF totals with the trace.

## 8. AWS choices and operating cost

Amazon Bedrock inference is required. Use it for real email extraction, not a cosmetic summary after hard-coded parsing. A structured-only run can bypass inference if parsing is unambiguous. Start with a CLI invoking LangGraph; keep the pricing function local to the workflow. AgentCore is encouraged, not required. Distinguish actual deployment from options in the walkthrough.

| AgentCore capability | Decision for this scope |
|---|---|
| Runtime | First optional integration: host the same graph if a remote invocation can be demonstrated. Otherwise identify the CLI host and live Bedrock call separately. |
| Gateway | Defer. One in-process pricing function needs no remote discovery. Useful when an ERP or pricing service is separately owned and shared. |
| Memory | Defer managed memory. The Dashboard keeps a local, bounded revision history so corrections can be re-evaluated; durable approval evidence still belongs in an authenticated business record. |
| Identity | Defer delegated user access. Use IAM for the Bedrock caller. Routing to a role does not authenticate an approver. |
| Observability | Start with structured application events and Bedrock usage data. Use managed tracing if deployed and verified; do not label local logs as AgentCore traces. |
| Code Interpreter | Not needed. Reviewed, versioned functions calculate prices. |
| Browser | Not needed. No web-only supplier or customer portal is in scope. |

**Region:** prefer Asia Pacific (Malaysia), `ap-southeast-5`, for production data subject to customer requirements. Check the exact model, endpoint, inference-profile destinations, storage, logs and any AgentCore components before claiming residency. Evaluate Singapore (`ap-southeast-1`) only with approved cross-border processing. Report the actual demo region separately.

**Cost evidence:** record run ID, input types, model ID, region, calls including retries, input/output tokens, tool latency, elapsed time and issue counts without logging raw customer documents. For per-million-token rates, sum `(input_tokens × input_rate + output_tokens × output_rate) / 1,000,000` across calls. Cite the actual model, regional rates and date. Add applicable hosting, tools, storage and logging costs or label the figure **inference only**. Zero model calls does not imply zero total cost.

**Scope limits:** the target is the supplied digital layouts, not arbitrary scanned drawings, CAD interpretation, manufacturability certification, live capacity planning or authenticated order release. The demo ends with reviewable drafts.

## V4 intake — acceptance and limits

The Dashboard accepts editable text plus 0–6 named, base64-encoded files (8 MiB total, including EML attachments). TXT and plain-text EML supply text evidence, CSV supplies rows (`part,material,qty,tol,mass,cycle,finish` in mm, kg and minutes), and the existing first-sheet, first-slide and first-page digital layouts remain supported. This is format dispatch, not arbitrary document classification. A–F in the UI populate editable inputs (E is a clean email fixture, F a complete drawing). Legacy explicit case requests and CLI samples remain for regression. No implicit sample fallback in chat or Dashboard.

Operator intent uses English/Chinese rules. Attachments are evidence, not authorization. Missing usable facts prompt clarification. Requests for unauthorized approval or sending must not execute. Review-only bypasses pricing and rendering; attachments alone default to draft preparation. Revision memory is local and bounded: earlier turns are sent to the model as context only and are explicitly excluded from extraction. Qwen/Bedrock extraction uses a manufacturing-specific system prompt and checks copied values against source passages. Offline uses a limited grammar. The model does not set rates, amounts or approval. Source matching is not proof of semantic correctness. Unsupported layouts can block a batch. Live V4 provider and cloud acceptance are separate from offline testing.

New acceptance case: BRK-200, 600 pcs, AL6061, ±0.10 mm, 0.40 kg, 6 min, anodised ⇒ MYR 16,050.00; missing customer or RFQ requires internal confirmation. “Please prepare a quotation for the attached files” without evidence must never load sample A.

## V4 sessions and revisions — contract

A first submission returns `session_id` and revision `R1`. A revision request carries only `session_id` and `supplements` (1–20 items, each non-empty and at most 8,000 characters); mixing in `message`, `files` or `review_only` is invalid. Rules enforced in code:

1. **One batch, one revision.** All supplements submitted together are analysed once and produce exactly one new revision. Order within the batch is stable.
2. **No silent duplicates.** Repeating a supplement already stored, or repeating one inside the same batch, is rejected and creates no revision.
3. **Evidence required.** A batch whose items contain no part plus at least one usable value is rejected. A malformed item rejects the whole batch atomically; the stored session is unchanged.
4. **Completion is derived, never asserted.** An issue present in the previous revision but absent now is reported as `COMPLETED` with `resolved_revision`. The caller cannot mark an issue complete directly.
5. **Append-only revisions.** Only the latest revision accepts supplements. Earlier revisions remain retrievable read-only via `GET /api/sessions/<id>/<n>`.
6. **Supplements are evidence, not authority.** They cannot approve a discount, override a rate or release a line that still lacks a required input. Authorization remains an authenticated human action outside this demo.
7. **Bounded context.** For a model-mode revision, prior user and agent turns are supplied as conversation context with an explicit instruction not to extract from them; only the current supplement is extracted.
8. **Storage.** `SESSION_STORE` selects the local JSON directory. `server.py` defaults to `outputs/sessions`; direct Uvicorn startup defaults to the OS temporary directory. A per-session lock serialises concurrent revisions. This is a working record, not an audit trail.

## 9. Delivered increments beyond the original sample CLI

The original CLI established deterministic pricing and the four-file acceptance cases. The current repository adds the following increments without moving business rules into the browser or model:

| Increment | Design rationale | Current boundary |
|---|---|---|
| Provider seam in `src/llm.py` | Keep extraction interchangeable while pricing and review remain unchanged. A failed configured provider blocks the run rather than silently becoming offline. | Live Qwen is verified; Bedrock remains simulated in tests. API keys are not written to model-call logs. |
| V4 request intake and intent guard | Validate untrusted text, files and requested intent before invoking the workflow. Attachments are evidence, not instructions or approval. | Local HTTP is verified. Unsupported layouts fail closed; arbitrary email understanding is not guaranteed. |
| Append-only sessions and supplements | Turn a hold into a task continuation: new evidence creates one revision, resolved issues are derived, and earlier revisions remain inspectable. | Local JSON working memory, not managed AgentCore Memory or an authenticated audit trail. |
| Evidence-first web workbench | Let a reviewer inspect source locators, cost traces, exceptions and generated artifacts in one place. | No authenticated approval action or outbound delivery. |
| Line-linked review queue | Let a reviewer move from a quotation line to its issues without duplicating business ownership rules in JavaScript. | Filtering is a view concern, not a data-security boundary. |
| Alibaba Cloud chat adapter | Exercise remote hosting of shared business code while keeping the AWS target explicit. | Stateless, last-message chat; no Dashboard revisions or PDF download. Hosted attachment transport is unverified. |
| Cases E and F | Add a clean repeat-order email and a complete drawing so the suite tests more than the original conflict-heavy RFQ. | Reconstructed fixtures, not customer originals. |

### Review-group data contract

`POST /api/quote` and both session-history GET routes return `review_groups` alongside the unchanged `review.issues` and `completed_issues` arrays:

- `pending.parts[part]` and `completed.parts[part]` contain indices into their respective original issue arrays. Every quotation-line part is present even when its array is empty.
- `pending.rfq` and `completed.rfq` contain issues whose scope is not a quotation-line part, including `RFQ` itself.
- Groups contain indices only, never copies of issue objects. Filtering therefore cannot create two disagreeing versions of an issue.
- History responses are grouped when returned, so old session files need no migration and R1 cannot inherit R2's completed grouping.
- A new result or historical revision starts in **All reviews**. Selecting a line filters the main list to that part and places RFQ-wide items in a separate collapsible region. The total review count remains the whole-quote count.

The detailed interaction and edge-case contract is in [Review queue linkage design](specs/2026-12-14-review-queue-line-filter-design.md).

## 10. Current verification and delivery status

Repository verification on **2026-12-14**: `python -m pytest -q` completed with **103 tests and 16 subtests passed**. This includes simulated Bedrock and Qwen responses; the test count is not a count of live cloud calls.

| Evidence area | Verified result | Not claimed |
|---|---|---|
| Offline regression | A = MYR 74,679.00; C = MYR 24,329.00; E = MYR 43,640.00; F = MYR 13,425.00; D produces no monetary subtotal. | Arbitrary document layouts or OCR. |
| Revision loop | C R1 = MYR 24,329.00; confirming CVR-310 at 800 produces R2 = MYR 65,993.00 and completes the conflict at R2. Duplicate evidence is rejected atomically. | Authenticated approval, managed memory or an immutable audit service. |
| Live Qwen | Real DashScope extraction calls have been observed with usage records and no API keys in logs. | Amazon Bedrock inference or AWS-region residency. |
| Review grouping | API tests cover index partitioning, empty part groups, all A–F cases, R2 completion and R1 history regrouping. | Filtering as authorization or a separate pricing decision. |
| Alibaba Cloud hosting | Deployment and hosted Chat Completions result records for samples A and C exist; raw hosted responses and `usage` are not archived. | Hosted V4 attachments, Dashboard revisions, PDF download or Amazon AgentCore deployment. |
| Amazon Web Services | The Bedrock adapter and deployment path remain in the repository. | Live Bedrock and Amazon Bedrock AgentCore remain unverified because the AWS account was suspended. |

The delivery distinction is intentional: **local workbench evidence demonstrates the complete task loop; Alibaba Cloud evidence demonstrates a limited remote adapter; neither is represented as AWS acceptance.**
