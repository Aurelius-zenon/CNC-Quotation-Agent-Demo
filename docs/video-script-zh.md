# 视频中文提示稿（配套 video-script.md）

用法：中文是"要说什么"，英文是"照着念的关键句"。不用逐字背，记住每条要点即可。
总时长约 9:00，语速放慢，一句一停。

---

## ① 开场 0:00–0:35

**目的**：10 秒内让人知道你是谁、做了什么、最重要的设计主张。

**要说的**
- 我是 Ziyi，这是 AI Engineer 作业：把客户询价变成报价单
- 作业要三件事：多格式抽取、确定性定价、标记需要人判断的地方
- 最重要一句：模型只负责读和写，永远不定价

**必念英文**
> The model reads and writes. It never sets a price.

**屏幕**：仓库目录 → 四个样例文件

---

## ② 架构 0:35–2:20

**目的**：展示你分得清"哪段该 AI、哪段该代码"，并答完 AgentCore 必答题。

**要说的（按五段走）**
1. 抽取：四个读取器，输出同一种记录格式，下游分不出来源
2. 归一：按零件号合并；冲突有固定优先级——受控图纸 > 销售表格 > 邮件正文；规则解决不了就挂起，不猜
3. 定价：纯 Python 函数；公差选费率、材料表给单价、250 元 setup 按数量摊；Decimal 两位小数
4. 判定：六条升级规则（缺数量/未知材料/非标公差/跨文件冲突/超政策折扣/大额报价），每条都有可追溯代码
5. 渲染：一份快照同时产出报价 PDF、回复邮件、内部审查清单

**AgentCore 必答（一定要说）**
- **计划使用（尚未部署）** Runtime 跑容器、Gateway 暴露定价与解析工具、Memory 存会话（用于追问未确认数量）
- **没用** Code Interpreter：定价本身就是确定性代码，再让模型生成代码反而更差
- **没用** Browser：这个任务不需要联网查资料
- **Identity**：生产环境用于审批人签署，本版审批只是待处理状态
- **Observability**：计划用于查看 trace，尚未验证

**必念英文**
> The pricing stage has no model access at all.

**屏幕**：设计文档架构章节 → `src/` 目录树

---

## ③ 诚实说明 2:20–2:50

**目的**：30 秒讲清现状——Bedrock/AgentCore 仍未验证，但已接入并验证了一条真实可用的大模型路径（阿里云百炼 Qwen）。陈述，不道歉。

**中文提示**
> AWS 在身份验证时暂停了我的账号。为了找到能稳定使用 Bedrock 和 AgentCore 的账号，我把能想到的办法都试了——虚拟卡、换网络节点、干净 IP——但还是没能稳定用这两个服务。所以 Bedrock 推理和 AgentCore 部署依然**没有验证**，我不会假装它们可用。
>
> 但我不想只交一个离线 Demo。我加了第二条真实 provider：阿里云百炼 DashScope，用它的 OpenAI 兼容端点调用 Qwen。这条路已经接通、跑的是真实模型调用，而且产出的报价和确定性引擎完全一致——因为模型只负责从邮件里抽事实，从不参与定价。每次调用都会写日志，API key 会脱敏。所以接下来你看到的是一个真正在线的模型，不是桩。

**必念英文（约 30 秒）**
> AWS suspended my account during identity verification. I tried everything I could think of to get reliable access to Bedrock and AgentCore — a virtual card, alternative network nodes, a clean IP — and I still couldn't get reliable access. So Bedrock inference and an AgentCore deployment remain **not verified**, and I won't pretend otherwise.
>
> Rather than ship an offline-only demo, I added a second live provider: Alibaba Cloud DashScope, using the Qwen model through its OpenAI-compatible endpoint. That path is wired, runs a real model call, and produces exactly the same quote as the deterministic engine — because the model only extracts facts from the email; it never prices anything. Every call is logged with a masked API key. So what you'll see next is a genuinely live model, not a stub.

**念法**
- 说完 “I won't pretend otherwise” 停半拍，再讲 Qwen 那段。
- 重读 “genuinely live model, not a stub”，明确不是桩。
- 全程不道歉、不说 unfortunately，语速放慢，看着镜头
- 最后一句说完直接切屏幕，不停留

**屏幕**：终端里错误行停 2 秒 → 回仓库

---

## ④ 演示一：只喂邮件 2:50–4:20

**目的**：证明定价正确，用 brief 给的 21.20 做锚点。

**要说的**
- 5 行出来，3 行定价、2 行挂起——挂起是正确答案，不是失败
- 挑 Line 1 现场算一遍，让观众能跟着核对
- Line 2 公差 ±0.02 进五轴档，所以 40.89
- Line 4 数量 "to follow"，setup 要除以数量，没数量就没有诚实的单价
- Line 5 两个独立问题：Ti Gr5 无价、±0.005 无费率，双重拦截
- 小计 74,679，挂起行不计入、不估算

**必念英文（口语版，约 85 秒）**
> First run: just the email, nothing else attached.
> Five lines come out. Three priced, two held. And the held ones are the right
> answer — they're not failures.
> Let me do one line out loud so you can check the maths.
> Mounting bracket. Zero point four kilos at eighteen a kilo — seven twenty.
> Six minutes at two ringgit — twelve. Anodise, one fifty. And setup, two fifty
> spread over five hundred pieces — fifty cents. Total: twenty one ringgit
> twenty.
> That's the number in the brief's worked example. It's the anchor I calibrated
> the engine on.
> Drive shaft next. Looks similar, but the tolerance is plus minus zero point
> zero two — that tips it into the five-axis band at three fifty a minute. So
> forty ringgit eighty nine.
> Now the two holds.
> Line four, the spacer. Quantity says "to follow". Setup is divided by
> quantity, so with no quantity there's no honest unit price. I'd rather hold it
> than invent one.
> Line five, the valve housing. Two separate problems. The material is Ti Gr5,
> and that's not on our price list. And five microns is tighter than any standard
> rate. Both fail closed.
> Subtotal: seventy four thousand, six hundred and seventy nine ringgit. Held
> lines are excluded — never estimated.

**念法**
- 每个数字前微微停顿，让观众眼睛跟上
- "I'd rather hold it than invent one" 说慢一点，这是全段的态度句
- "seventy four thousand, six hundred and seventy nine" 分三段读，不要一口气

**屏幕**：review.json → quote.pdf → reply.txt（指"缺什么"那段）

---

## ⑤ 演示二：四个文件 4:20–5:50

**目的**：展示冲突处理，这是整道题的核心考点。

**要说的**
- 图纸说 800，表格说 1000，邮件也说 1000——两份文件对一份文件
- 规则上受控图纸（Rev B）优先；但不愿在一千件订单上悄悄覆盖两份客户文件
- 所以这一行带冲突码挂起，回复邮件把两个数字都回给买方，请其确认
- 设计主张：**解决歧义，同时让人看见你怎么解决的**
- 因为挂起，小计降到 24,329，比只喂邮件还低——这是对的，丢一行好过按假设定价
- 另外两个标记：15% 新客折扣超政策上限 8% → 转销售经理审批，不悄悄进 PDF；总额超阈值 → 整单审批

**必念英文（口语版，约 85 秒）**
> Now the same RFQ, with every attachment.
> Watch what happens to the pump cover.
> The drawing says eight hundred pieces. The spreadsheet says a thousand. So does
> the email. Two documents disagree with the third.
> My rule says the controlled drawing wins — it's revision B, it's the
> engineering source of truth. But I'm not going to quietly overwrite two
> customer documents on a thousand-piece order. That's how you end up in a
> dispute three weeks later.
> So the line is held, with a conflict code, and the reply quotes both numbers
> back and asks the buyer which one is right.
> That's the design choice I care most about here: resolve the ambiguity, and
> still show the human what you resolved.
> Because of that hold, the subtotal drops to twenty four thousand, three hundred
> and twenty nine. Lower than the email-only run — and that's correct. Losing a
> line because we can't price it honestly beats pricing it on an assumption.
> Two other flags. The customer asks for fifteen percent off as a new customer.
> Policy tops out at eight, so it becomes a discount exception for the sales
> manager — it doesn't quietly appear in the PDF. And the quote crosses the
> large-quote threshold, so the whole thing needs approval before it goes out.

**念法**
- "Watch what happens to the pump cover" 说完停一秒，再报数字
- "resolve the ambiguity, and still show the human what you resolved" 放慢，这是全片的核心句
- "Lower than the email-only run — and that's correct" 要坚定，别解释成缺陷

**屏幕**：review.json 的 issues → PDF 备注区

---

## ⑥ 修订闭环 5:50–6:35

**目的**：证明这是一个能接受纠正、保留历史的 Agent，而不是一次性表单。

**要说的**
- 挂起不是终点：审核人就地补充 `CVR-310 qty: 800`，同一管线重跑
- 生成 R2：冲突标记 Completed · R2，泵盖按 800 件定价，小计从 24,329.00 变为 65,993.00
- R1 仍可回看；重复提交同一条补充会被拒绝，双击不会悄悄改报价
- 补充证据是证据不是授权：不能批准 15% 折扣，也不能放行仍缺费率的零件

**必念英文（口语版，约 45 秒）**
> A hold is not the end of the task. The reviewer can answer the question here,
> and the agent reruns the same pipeline.
> I confirm eight hundred pieces. That creates revision two. The conflict is
> marked completed at R2, the cover is priced on the confirmed quantity, and the
> subtotal moves from twenty four thousand three hundred and twenty nine to sixty
> five thousand nine hundred and ninety three.
> Revision one is still readable. Submitting the same supplement twice is
> rejected. And a supplement is evidence, not authority: it cannot approve the
> discount, and it cannot release a part that still has no rate.

**屏幕**：Review queue → CVR-310 加入补充批次 → Continue analysis → R2 → 点上一版箭头

---

## ⑦ 区域、成本、可追溯 6:35–7:30

**目的**：答完 brief 里"生产选哪个区、怎么控成本"这一题。

**要说的**
- 区域：演示在新加坡；生产把客户数据与记忆放马来西亚区，模型调用放模型可用的区——数据不搬，调用来回
- 成本三个杠杆：小模型（抽取是阅读不是推理）、每份文档一次调用而非每行一次、结构化输入完全不调模型（Excel 路径零推理）
- 每单成本：几千 token，不到一分钱；Runtime 每 vCPU 小时约 9 美分，一单只跑几秒，真正的成本大头是人工审核
- 可追溯：每行带规则轨迹（材料价、公差档、利润率、折扣档）；客户三个月后质疑，你指规则不指模型

**必念英文（口语版，约 90 秒）**
> Three things the brief asks for explicitly. Region, cost, traceability.
> Region first. This demo runs in Singapore. For a Malaysian customer in
> production I'd split it: customer data and memory in the Malaysia region, model
> calls wherever the model is actually available. Personal data stays in country,
> inference can fall back. If the model isn't in Malaysia yet, you don't move the
> data — you move the call.
> Cost next. Three levers.
> One: use a small model. Extraction is reading, not reasoning — Nova Lite is
> enough.
> Two: one call per document, not one per line. Five parts in one file is one
> request, not five.
> Three, and this is the big one: if the input is already structured, don't call
> the model at all. The Excel path never touches it. In this RFQ, two of the four
> documents need zero inference.
> So per quote: a few thousand tokens each way, fractions of a cent. Runtime is
> about nine cents per vCPU-hour and a quote runs for seconds, so the dominant
> cost isn't the model — it's the human review.
> Last one, traceability. Every line carries a rule trace: which material rate,
> which tolerance band, which margin, which discount tier. If a buyer disputes a
> price three months later, you point at a rule, not at a model. That's the
> difference between an audit and a shrug.

**念法**
- "you don't move the data — you move the call" 停顿在破折号处，这是全段最漂亮的一句
- "Three, and this is the big one" 提高一点音量，把注意力拉回来
- "an audit and a shrug" 说完停住，直接切屏幕，不要补解释

**屏幕**：review.json 的 trace → 设计文档里的定价规则表

---

## ⑧ 局限与收尾 7:30–9:00

**要说的（按优先级）**
1. OCR 与自由格式邮件：现在邮件解析期待编号列表，真实买家写散文，还常附扫描图纸
2. 冲突规则是政策不是真理：800 vs 1000 应该自动触发澄清邮件，而不只是挂起
3. 审批只是状态字段不是工作流：需要队列、审计轨迹、以及"谁签的字"；本地已有修订历史，但它是工作记录，不是带身份认证的审计日志
4. 线上路径：本次录屏里的真实模型是阿里云百炼 Qwen（DashScope），真实调用、密钥脱敏写日志；Bedrock 与 AgentCore 脚本和接口都在，有 sandbox 就能演示它们也跑起来

**必念英文（口语版，约 70 秒）**
> What I'd fix next, in order.
> One: OCR and free-form email. Today the email parser expects a numbered list.
> A real buyer writes prose, and half of them attach a scanned drawing.
> Two: the conflict rule is a policy, not the truth. Eight hundred versus a
> thousand should probably trigger a clarification email automatically, not just
> a hold.
> Three: approval is a status field, not a workflow. It needs a queue, an audit
> trail, and a name attached to the decision.
> And four: the live path. In this recording the live model is Alibaba Cloud
> Qwen via DashScope — real calls, logged with masked keys. The Bedrock and
> AgentCore interfaces are scripted and in place; I'd rather show those running
> live too, which is what a sandbox account would let me do.
> That's it. The README has the commands, the rule IDs, and the known limits.
> Thanks for watching.

**念法**
- 四条用 "One / Two / Three / And four" 起句，节奏清楚，不要加 "firstly, secondly"
- 第 4 条语气要收住，别听起来像抱怨账号
- 最后一句说完停一秒再结束录制

---

## 九、录制前 30 秒自检

- 屏幕上没有密钥、账号 ID、凭证页
- 终端字号够大（≥16pt），1080p
- 三个数字能脱口而出：**21.20 / 74,679.00 / 24,329.00**
- 诚实说明那段 30 秒内讲完，语气平稳，不解释太多
- 只宣称 Qwen/DashScope 真实在线；不宣称 Bedrock 或 AgentCore 已在线
- 屏幕上绝不出现完整 API key（日志里已脱敏为前 4/后 2）
