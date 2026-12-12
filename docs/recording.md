# Recording guide / 录屏用稿（替代旧版 video-script 两稿）

Use this guide instead of the earlier scripts. Choose one verified path in [the runbook](aws-runbook.md). Never show unrelated account details. Check each command returns successfully before opening the corresponding new output directory.

```powershell
$py = '.\.venv\Scripts\python.exe'
$mode = 'offline' # change only after live acceptance: bedrock or agentcore
& $py rehearse.py $mode A
& $py rehearse.py $mode B
& $py rehearse.py $mode C
```

## 0:00–1:30 · 先交代运行位置，只念验证过的一句

- **Offline**: “This is an offline rehearsal. The local grammar reads the sample email. I haven't demonstrated live Bedrock inference or hosted execution in this run.” 此版本不满足实际 Bedrock 调用要求。
- **Bedrock**: “The graph runs on my laptop. Bedrock extracts ordered part identifiers and commercial requests. Code checks the result against the email and parses the manufacturing values. No AgentCore deployment is required for this path.” 展示 A 的真实模型、区域、请求及 token。
- **AgentCore**: “The client sends a case identifier to AgentCore Runtime. The hosted graph reads packaged examples, calls Bedrock for email and returns the drafts.” 展示 READY、调用时间和 A 的两种请求 ID。不是实时上传文件。

“The files are reconstructions of the supplied screenshots. LangGraph reconciles all the evidence before pricing. Runtime is the hosting option. The single pricing function needs no Gateway. A batch needs no conversational Memory. IAM controls AWS access; delegated Identity and authenticated approval are outside this demo. Execution JSON is application telemetry, not managed Observability. Code Interpreter and Browser add no value to fixed arithmetic or supplied files.”

## 1:30–3:40 · 对比 A、B 的 PDF、邮件、审核事项

“Three lines qualify. Both paths give MYR 74,679.00, but only the email contains the extra 15% request and delivery terms. The spreadsheet and slide need no model call. The priced subtotal excludes held lines.” 打开两个最新目录，不以随机报价编号或 PDF 字节比较。

## 3:40–5:00 · 加入图纸后运行 C

“The drawing says 800 covers, while two other sources say 1,000. A drawing revision doesn’t settle the commercial quantity. The cover goes on hold, leaving MYR 24,329.00. The draft asks the buyer for the correct quantity and for the spacer quantity.” 展开 CVR-310 的 evidence、reply.txt 及 PDF 的 HOLD 区。

## 5:00–7:00 · 展示计算、授权边界与测试

“BRK-100 costs 21.20. My assumption is a 25% gross margin before the 5% volume discount, so the rounded net unit is 26.85. The titanium part lacks both a material price and a machine rate. Neither is a customer discount decision. I assumed a MYR 50,000 approval threshold. The 15% request independently triggers review even in C. Pending means routed, not approved. No email is sent.”

运行 `& $py -m pytest -q`。解释失败测试使用模拟响应，不代表云端记录。可选 D：图纸没有工时，不返回零元报价。

## 7:00–8:00 · 成本与限制

打开同次 execution.json。离线说 “This run made zero inference calls; I have no measured live cost.” 在线展示实际 token、耗时和带日期的定价依据；仅在有费率时展示 inference_only_usd，不把它称为 AWS 全部成本。

“For Malaysian production data, I’d first check Malaysia region availability and actual inference destinations. Singapore would need customer approval if processing crosses the border. The current demo targets supplied layouts. I would next validate additional drawing formats and bind authenticated approvals to immutable quote revisions.”
