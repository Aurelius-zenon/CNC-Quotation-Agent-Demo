# Final recording script / 最终录制讲稿

Target length 8:30–9:00. English narration. This file supersedes the earlier
`video-script*.md` drafts.

## Before you record

| Item | Setup |
|---|---|
| Browser | One window, `http://localhost:8080`, zoom 100%, bookmarks bar hidden |
| Terminal | One PowerShell window at `f:\AWS_Demo`, font size 15, no `.env` contents visible |
| Screen | 1920×1080 or 2560×1440, record the browser window only |
| Never show | `DASHSCOPE_API_KEY`, `.env`, AWS keys, the account suspension email |
| Confirm first | `pytest -q` returns 92 passed; Qwen mode is enabled in the UI |
| Fallback | If Qwen fails live, switch to Offline and say one line: "This run uses the deterministic path." |

Rule: every number you say must be on screen when you say it.

---

## 0:00–0:25 · Cold open

**Screen:** The workbench at rest, case C selected, not yet run.

> This is a quotation agent for a precision CNC shop. Customers send RFQs as
> email, Excel, PowerPoint and PDF drawings. The agent turns that mess into a
> priced quotation, and it never invents a number.

---

## 0:25–1:10 · The rule that shapes everything

**Screen:** Point at the headline, then the release gate panel.

> Four formats, one job. Three things break a naive solution.
>
> One, the files disagree. Two, some fields are simply missing. Three, a model
> asked to quote will happily make up a price.
>
> So the design rule is: the model reads and writes. It never sets a price.
> Pricing is a deterministic function, and the quote stays a draft until a human
> approves it.

---

## 1:10–2:20 · Architecture

**Screen:** Point at the five-stage pipeline strip.

> Five stages. Extract, reconcile, price, review, render.
>
> Extract pulls parts out of each format. Reconcile merges them into one
> canonical RFQ and resolves conflicts by rule. Price is pure arithmetic on
> rates. Review applies policy: what needs a human. Render writes the PDF, the
> reply and the internal review list.

**Screen:** Scroll to the cost build of a priced line, briefly.

> The model appears in exactly one place: reading unstructured text. It has no
> access to the pricing path. That is not a prompt instruction, it is a module
> boundary.

**Screen:** Switch to case B, run it.

> Structured input proves the point. Workbook and slides need zero model calls,
> and they still produce the same number.

---

## 2:20–2:50 · Status, stated plainly

**Screen:** Nothing new on screen. Do not open the AWS console.

> One note on hosting. I built this to run on Bedrock AgentCore, Runtime,
> Gateway and Memory. The AWS account I registered was suspended during identity
> verification, so I could not deploy or record a live run.
>
> What you are seeing is real execution of the real pipeline, with a real model
> on the extraction step. Not a mock, and not a video of something I did not run.

---

## 2:50–4:10 · Demo one: email only

**Screen:** Select case A, mode Qwen, press Run. Let the pipeline animate.

> Only the email. Five lines come out: three priced, two held.
>
> The held ones are the correct answer, not a failure.

**Screen:** Expand BRK-100.

> Let me do one line out loud. Mounting bracket. Zero point four kilos at
> eighteen a kilo, seven twenty. Six minutes at two ringgit, twelve. Anodise,
> one fifty. Setup of two fifty spread over five hundred pieces, fifty cents.
> Unit cost: twenty one ringgit twenty.
>
> That matches the worked example in the brief. It is the anchor I calibrated
> the engine on.

**Screen:** Collapse it, hover the second line.

> The drive shaft looks similar but the tolerance is plus minus zero point zero
> two, which moves it into the five-axis band at three fifty a minute. Forty
> ringgit eighty nine.

**Screen:** Expand SPC-050 and HSG-400 in turn.

> Line four, the spacer. Quantity says "to follow". Setup is divided by quantity,
> so with no quantity there is no honest unit price. I hold it.
>
> Line five, the valve housing. Two independent failures: titanium is not on our
> price list, and five microns is tighter than any standard rate.
>
> Subtotal, seventy four thousand six hundred and seventy nine. Held lines are
> excluded, never estimated.

---

## 4:10–5:40 · Demo two: the disagreement

**Screen:** Select case C, press Run.

> Now the same RFQ with every attachment. Watch the pump cover.

**Screen:** Point at CVR-310 showing ON HOLD.

> The drawing says eight hundred. The spreadsheet says a thousand, and so does
> the email. Two documents disagree with the third.
>
> My rule says the controlled drawing wins, because it is revision B and it is
> the engineering record. But I am not going to quietly overwrite two customer
> documents on a thousand-piece order. That is how a dispute starts three weeks
> later.
>
> So the line is held, and the reply quotes both numbers and asks the buyer which
> one is right.

**Screen:** Point at the subtotal.

> Because of that hold, the subtotal drops to twenty four thousand three hundred
> and twenty nine. Lower than the email-only run, and that is correct. Losing a
> line we cannot price honestly beats pricing it on an assumption.

---

## 5:40–6:25 · The correction loop

**Screen:** Stay on case C. In the Review queue, click the CVR-310 conflict and add it to the supplement batch.

> A hold is not the end of the task. The reviewer can answer the question here, and the agent reruns the same pipeline.

**Screen:** The editor pre-fills `CVR-310` and `qty: 800`. Press Continue analysis. Let revision R2 render.

> I confirm eight hundred pieces. That creates revision two. The conflict is now marked completed at R2, the pump cover is priced on the confirmed quantity, and the subtotal moves from twenty four thousand three hundred and twenty nine to sixty five thousand nine hundred and ninety three.

**Screen:** Click the previous-revision arrow, then next. Open the details dialog briefly.

> Revision one is still readable. Nothing is overwritten. The history records the request and the supplement, not just the final number.
>
> Two guardrails matter here. Submitting the same supplement twice is rejected, so a double-click cannot quietly change the quote. And a supplement is evidence, not authority: it cannot approve the fifteen percent discount, and it cannot release a part that still has no rate.

---

## 6:25–7:20 · The three outputs

**Screen:** Review queue tab.

> Every exception carries an owner and a next action. Nothing here is a vague
> warning. The fifteen percent new-customer request sits here as a discount
> exception, because policy tops out at eight. It never quietly appears in the
> PDF.

**Screen:** Reply draft tab.

> The customer reply is generated from the same data. It restates the parts,
> gives the amount we can stand behind, and asks for the two missing facts.

**Screen:** Quote PDF tab, then the Model trace tab.

> The PDF is the deliverable that would actually be sent, once approved. And
> this is the trace: provider, model, request ID, tokens, latency. Every model
> call is logged with the key masked.

---

## 7:20–8:15 · Region, cost, traceability

**Screen:** Keep the trace tab open.

> Three things the brief asks about explicitly.
>
> Region. This runs in Singapore. For a Malaysian customer in production I would
> keep customer data and memory in the Malaysia region and call models wherever
> they are available. If the model is not local yet, you move the call, not the
> data.
>
> Cost. Three levers. A small model, because extraction is reading, not
> reasoning. One call per document, not one per part. And no model call at all
> when the input is already structured. Two of these four documents cost nothing.
> A quote is a few thousand tokens, so the real cost is the human review, not
> inference.
>
> Traceability. Every price carries its rule IDs: the material rate, the
> tolerance band, the margin, the volume tier. If a buyer disputes a price in
> three months, we point at a rule, not at a model.

---

## 8:15–9:00 · Limits, and close

**Screen:** Return to case C at the top of the quote panel.

> What is missing, in order of priority.
>
> The offline email parser expects a numbered list, not free prose. There is no OCR for scanned drawings. Approval is a routed status, not a signed workflow, and revision history is a local working record, not an authenticated audit log. And the AgentCore deployment is written and ready, but not demonstrated on a live account.
>
> That last one is the honest gap. I would rather show you exactly what runs than describe something I did not run.
>
> The repository has the commands, the rule IDs and the known limits. Thanks for watching.

---

## Timing check

| Segment | Length | Cumulative |
|---|---|---|
| Cold open | 0:25 | 0:25 |
| Rule and design | 0:45 | 1:10 |
| Architecture + case B | 1:10 | 2:20 |
| Status note | 0:30 | 2:50 |
| Demo A | 1:20 | 4:10 |
| Demo C | 1:30 | 5:40 |
| Correction loop | 0:45 | 6:25 |
| Outputs | 0:55 | 7:20 |
| Region / cost / trace | 0:55 | 8:15 |
| Limits + close | 0:45 | 9:00 |

If you run long, cut the drive-shaft sentence in Demo A and the PDF tab in
Outputs. Never cut the status note or the CVR-310 explanation. The correction
segment is what proves this is an agent, not a one-shot form; keep it if at all
possible.
