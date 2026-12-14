# CNC 报价 Agent

[English README](README.md) · [业务决策与验收规格](docs/quotation-agent-spec.md)

LangGraph 将 CNC 询价资料（RFQ）整理成报价 PDF 草稿、客户回信草稿和内部复核清单。模型提取候选事实，Python 按版本化费率表计算价格，并将异常交给相应人员处理。

**核心设计主张：模型只负责读懂和写顺，价格一律由确定性代码算出。** LLM 没有任何定价能力，这是刻意的。

> **原题要求使用 Amazon Bedrock，目前尚未满足。** AWS 账号验证受阻，未完成真实 Bedrock 调用验收。阿里云 AgentCore 与 Qwen 仅用于替代演示，**不构成已满足 Amazon Bedrock 要求的证据**，也不能证明已部署 Amazon Bedrock AgentCore。原题鼓励使用 Amazon Bedrock AgentCore，但不强制要求。

## 交付物

| 交付项 | 位置 | 内容 |
|---|---|---|
| 交付说明与运行指引 | `README.zh-CN.md`（本文件）与 `README.md` | 交付了什么、验证了什么、哪些没验证，以及各入口的启动方式 |
| 源码 | 本仓库 `main` 分支 | `src/` 下 13 个模块、8 个测试文件、`samples/` 样例、`web/` 工作台资源，以及构建、服务与演练入口 |
| 业务决策与验收规格 | [`docs/quotation-agent-spec.md`](docs/quotation-agent-spec.md) | 定价规则、权限边界、异常路由、审核队列契约、验收案例与已知边界 |
| 操作指南 | `user-guide.en.pdf`（英文）与 `user-guide.pdf`（中文），随交付附件发送 | 带运行界面截图的分步指南，覆盖从录入到修订的完整流程 |
| 部署包 | `cnc-quotation-agent-agentcore.zip` 与 `cnc-quotation-agent-aliyun-selfcontained.zip`，随交付附件发送 | 纯源码包，以及带 Linux x86_64 依赖的同版本代码；两者均由 `build_aliyun.py` 重建，不含凭证、测试与文档 |

受时间限制未录演示视频，改由带截图的图文指南替代，演示的是本地工作台的同一套流程。指南中的表述不超出下方证据表的范围。

## AWS 设计与阿里云对应物

下表按功能对照，不表示两端 API 可以互换。最后一列说明哪些能力实际运行过，哪些仅供设计参考。

| AWS 设计 | 阿里云对应物或实现方式 | 实际使用与验证范围 |
|---|---|---|
| Amazon Bedrock Converse | 百炼（DashScope）/ Qwen | `src/llm.py` 支持两种服务。Qwen 有真实调用记录；Bedrock 适配器仅使用模拟响应测试。 |
| AgentCore Runtime | 阿里云 AgentCore 自定义代码 | 已有云端部署及 Hosted Chat Completions 样例 A、C 返回记录。当前仓库未归档云端原始响应、运行模式或 `usage`，因此该记录只证明托管对话调用，不单独证明云端 Qwen 抽取。V4 云端附件传输和工作台修订仍未验证。 |
| AgentCore Gateway | AgentCore 工具管理 / MCP | 两端均未使用托管网关。`src/pricing.py` 在进程内读取费率并定价。 |
| AgentCore Memory | AgentCore 记忆 | 两端均未使用托管记忆。工作台用本地 JSON 保存修订；聊天适配器只读取最后一条消息。 |
| AgentCore Identity | RAM 角色与服务权限 | 资源访问权限不等于报价审批权。未实现委托签批。 |
| AgentCore Observability / CloudWatch | AgentCore 运行日志 / 日志服务（SLS） | 可查看应用用量记录和阿里云运行日志，未验证托管式端到端追踪。 |
| AgentCore Code Interpreter | 隔离代码执行环境 | 未使用。定价执行经过审查的 Python 代码，不运行模型生成的代码。 |
| AgentCore Browser | 浏览器自动化 | 未使用。直接读取提交的资料，不访问供应商网站。 |

阿里云自包含部署包不含 `boto3`。后续 AWS 验收需使用下方完整环境，分别运行邮件和四文件样例，保留 AWS 请求 ID，并核对抽取字段、挂起原因和价格，而不只比较小计。

---

## 当前状态

| 项目 | 状态 |
|---|---|
| 四格式解析（txt / xlsx / pptx / pdf） | ✅ 已验证 |
| 确定性定价引擎（Decimal，两位小数） | ✅ 已验证 |
| 跨文件冲突检测与挂起 | ✅ 已验证 |
| 报价 PDF / 回复邮件 / 内部审查清单 | ✅ 已验证 |
| 单元与集成测试 | ✅ 103 项测试 + 16 项子测试通过（含模拟 Bedrock 与 Qwen 响应） |
| 真实 Qwen 调用（阿里云百炼 DashScope） | ✅ 本地真实调用已验证；A/C 的 request ID、token 和耗时见下表 |
| V4 自由文本 / 附件 intake 与意图分类 | ✅ 已验证（英文与中文；拒绝越权指令） |
| 多轮修订（`R1` → `R2` → `R3`）与补充证据 | ✅ 本地已实测（离线链路；Qwen 修订链路有单测） |
| 修订历史查询与问题完成状态 | ✅ 本地已实测 |
| 阿里云 AgentCore 自定义代码部署 | ✅ 已有部署及 Hosted Chat Completions A/C 返回记录；云端原始响应与 `usage` 未归档 |
| 真实 Bedrock 调用 | ❌ 未验证（账号被 AWS 暂停） |
| Amazon Bedrock AgentCore 部署 | ❌ 未部署（AWS 账号被暂停） |
| 统一模型调用记录（`logs/model_calls/*.jsonl`） | ✅ 已验证 |

**没有使用任何 mock 冒充线上能力。** 线上部分缺失就是缺失，README、规格文档和图文指南里都如实写明。

---

## 验收证据与记录边界

### 本地真实 Qwen 抽取（可复核）

以下两次均为 `provider=qwen`、`model=qwen-plus`，各有一次真实 DashScope 调用；密钥不写入本文。

| 运行 | 时间（UTC） | 业务结果 | 模型用量与请求证据 |
|---|---|---|---|
| A：只喂邮件 | 2026-12-12 12:57:35 | **MYR 74,679.00**；3 条定价、2 条挂起 | 513 tokens（453 输入 / 60 输出），2,117 ms；`chatcmpl-174968b4-1972-9507-83d3-e6e66a52a3ec` |
| C：四个文件 | 2026-12-12 12:57:53 | **MYR 24,329.00**；2 条定价、3 条挂起，含 CVR-310 数量冲突 | 513 tokens（453 输入 / 60 输出），2,556 ms；`chatcmpl-ba008795-3d3f-9282-b19c-fe4f6dfd9e0b` |

本机对应产物为 `outputs/qwen-c0111e73/review.json` 与 `outputs/qwen-2e4b7e19/review.json`；调用明细另见 `logs/model_calls/*.jsonl`。这些记录证明**本地真实模型抽取 + 确定性定价**，不被当作云端请求记录。

### 阿里云 AgentCore 云端记录

- 已有自定义代码部署，以及 Hosted Chat Completions 样例 A、C 返回结果的项目记录。这支持“同一个工作流已托管、远程聊天入口已调用”的表述。
- 当前仓库没有归档云端原始响应、运行模式、`usage` 或云端 request ID。因此**不宣称云端 Qwen 抽取已完成独立验收**，也不把上面的本地 A/C 金额和用量复制成云端结果。
- V4 云端附件传输、工作台多轮修订仍未验证；Amazon Bedrock 与 Amazon Bedrock AgentCore 仍未验证。
- 补齐云端 Qwen 验收的最小材料：A/C 的云端原始响应，其中应显示 `mode=qwen`、非空 `usage`、报价小计和挂起原因，并保留脱敏后的应用标识与调用时间。

---

## 快速开始

以下命令在 Python 3.14 下测试通过。全新检出：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
```

`samples/` 里的四个文件是按截图重建的，不是原始下载件。需要重建时运行
`python make_samples.py`，但不要覆盖你手工改过的样例。

启动本地审查工作台：

```powershell
.\.venv\Scripts\python.exe server.py
```

也可以直接运行 `python -m uvicorn src.webapp:app --host 127.0.0.1 --port 8080 --lifespan off`。

打开 `http://localhost:8080`。可以直接输入一段自由文本、上传 TXT / EML / CSV /
XLSX / PPTX / 数字版 PDF，或加载 A–F 示例（E 为干净复购邮件，F 为可定价的完整图纸）。价格、冲突和审批状态常显；辅助说明
在鼠标悬停对应标题时出现。

展开任一零件行可查看确定性成本构成与来源证据；选中零件后，审核队列会按零件过滤，
RFQ 级事项独立折叠，点击“全部审核”恢复完整列表。异常队列、客户回复、生成的 PDF
和模型调用轨迹也在此渲染。审查项可加入补充批次，重新分析会生成下一修订，并把
已解决的问题标记为在该修订完成。顶部保留 `R1 / R2` 翻页，详情弹窗显示需求与
补充证据历史。它与 CLI 共用 LangGraph 工作流，浏览器里没有任何定价逻辑。
原有 AgentCore `/ping` 与 `/invocations` 路由仍然可用。

---

## V4 输入与会话修订

- `POST /api/quote` 接受 `message`、`files`（最多 6 个，base64）、`review_only`、
  `mode`，以及后续修订用的 `session_id` 和 `supplements`。
- 先做意图分类：`CREATE_QUOTE` / `REVIEW_RFQ` / `CLARIFY` / `OUT_OF_SCOPE` /
  `UNAUTHORIZED`。要求批准、改费率或直接发送报价会被拒绝，不会执行。
- 第一次分析返回 `session_id` 与 `R1`。之后只提交
  `{"mode":"offline","session_id":"...","supplements":["CVR-310\nqty: 800"]}`，
  每批补充证据生成一个新修订（`R2`、`R3`……），报价编号同步加后缀。
- 已解决的问题标记为 `COMPLETED`，并记录解决它的修订号；历史修订可通过
  `GET /api/sessions/<session_id>` 与 `GET /api/sessions/<session_id>/<n>` 回看。
- 重复、空白或不含有效证据的补充会被拒绝，且不产生新修订。只有最新修订可编辑。
- 可通过 `SESSION_STORE` 指定本地 JSON 会话目录。`server.py` 默认使用 `outputs/sessions`，直接启动 Uvicorn 时默认使用系统临时目录。
- 补充证据是证据，不是授权：它不能批准折扣，也不能放行仍然缺数据的行。
- 实测：给案例 C 补充 `CVR-310 qty: 800` 后，小计从 R1 的 **MYR 24,329.00**
  变为 R2 的 **MYR 65,993.00**，数量冲突标记为 Completed · R2。
- 自由文本验收：`Please quote 600 pcs BRK-200, AL6061, 0.40 kg, 6 min, ±0.10 mm, anodised.`
  ⇒ **MYR 16,050.00**；缺客户或 RFQ 时要求内部确认；“Please prepare a quotation for
  the attached files” 在没有证据时绝不加载样例 A。
- `/invocations` 接受同样的请求但不带 `mode`（由服务端选择）。阿里云
  `aliyun_server.py` 是无状态聊天适配器，只读最后一条消息，不替代工作台。可发纯
  文本，或在客户端支持时发 `file` 类型内容块（`file.filename` + 内联
  `file.file_data`）。不抓取远程 URL。V4 的真实 Qwen 抽取与本地修订流程已验证，
  托管上传传输未验证。仅使用获授权数据，演示端点保持私有。

---

## 运行

`rehearse.py` 使用打包样例，提供 `offline`、`bedrock`、`agentcore` 三种演练路径。

```powershell
$py = '.\.venv\Scripts\python.exe'

# 只喂邮件
& $py -m src.main --mode offline samples/rfq_email.txt

# 喂 Excel + PPT
& $py -m src.main --mode offline samples/part_list.xlsx samples/part_spec.pptx

# 四个文件一起（触发图纸与清单的数量冲突）
& $py -m src.main --mode offline

# 只喂图纸
& $py -m src.main --mode offline samples/drawing_CVR-310_RevB.pdf
```

预期结果：

| 输入 | 小计 | 说明 |
|---|---|---|
| 邮件 / Excel+PPT | **MYR 74,679.00** | 三条线可定价 |
| 全部四个文件 | **MYR 24,329.00** | CVR-310 数量冲突被挂起，仅剩两条线 |
| 仅图纸 | 无小计 | 图纸没有加工周期，无法定价 |

每次运行生成独立目录 `outputs/offline-xxxxxxxx/`，内含：

- `quote.pdf` —— 给客户的报价单（草稿水印）
- `reply.txt` —— 回复邮件草稿
- `review.json` —— 内部审查清单（问题、证据、规则轨迹、调用用量）

**`review.json` 是内部文件，绝不要发给客户。**

---

## 处理流程

```
抽取 → 归一/校验 → 定价（或跳过） → 判定/升级 → 渲染
```

| 模块 | 职责 |
|---|---|
| `src/webapp.py` | 本地工作台、`/api/quote`、`/api/sessions`，并保留 AgentCore 路由 |
| `src/intake.py` | 公共请求校验、意图路由、修订策略与问题完成状态 |
| `src/text_intake.py` | 自由文本意图分类与证据保留式抽取 |
| `src/sessions.py` | 临时目录中的 JSON 修订持久化与并发锁 |
| `src/inputs.py` | 四种文档的原生解析 + 一条窄范围的编号邮件语法 |
| `src/main.py` | 编排：抽取、合并、定价、收集问题、渲染 |
| `src/pricing.py` | 确定性定价，输出 Decimal 轨迹 |
| `src/render.py` | 从同一份快照渲染三份产出 |
| `docs/quotation-agent-spec.md` | 规则 ID、利润率假设、AgentCore 取舍、区域与成本 |

`src/main.py`：抽取 → 归一/校验 → 定价（或跳过） → 判定/升级 → 渲染。离线模式
没有任何网络调用。样例 CLI 核对模型抽取的零件编号、折扣和交期；V4 自由文本模式
还可由在线模型提取制造参数，程序再根据原文证据校验。

限制：仅支持提供的版式，只读第一个 sheet、第一页幻灯片、PDF 第一页；无 OCR，
不支持任意自由格式邮件；schema 或解析错误可能导致整批中止；显式额外折扣一律转
人工；审批是待处理指派，不是已签署决定；修订历史是本地工作记录，不是认证审计
日志；没有认证审批 UI、没有对外发送；Amazon Bedrock AgentCore 未部署，阿里云 AgentCore 的已验证范围见上方证据表。

---

## 定价规则

```
单位成本 = 重量(kg) × 材料单价
         + 加工周期(min) × 机时费率
         + 表面处理
         + 250 / 数量

净单价 = 单位成本 / (1 - 25%) × (1 - 数量折扣)
```

| 规则 ID | 内容 |
|---|---|
| `MAT-AL` / `MAT-SS` | AL6061 18.00、SS304 22.00 MYR/kg；其他材料无标准价 |
| `CNC-3` | 公差 ≥ ±0.05 mm → 2.00 MYR/min |
| `CNC-5` | ±0.02 ≤ 公差 < ±0.05 mm → 3.50 MYR/min |
| （无 ID）公差 < ±0.02 mm | 无标准费率 → 挂起 |
| `FIN-A` / `FIN-N` | 阳极氧化 1.50 MYR/件；明确无表面处理为 0，未知工艺挂起 |
| `SET-1` | 250 MYR/行，按数量摊分 |
| `MARGIN-1` | 毛利率 25%，按售价计（非成本加成） |
| `VOL-1` | ≥500 件 5%，≥1000 件 8% |
| `MONEY-1` | 金额两位小数，四舍五入 |

**校准点**：Line 1 = `0.40×18 + 6×2 + 1.50 + 250/500 = 21.20`，与作业 brief 的
worked example 完全一致，这是整套引擎唯一的参考答案。

---

## 升级与挂起

每条被拦下的行都带一个可追溯的错误码：

| 错误码 | 触发条件 |
|---|---|
| `MISSING_QTY` | 数量为 TBC / "to follow" |
| `NO_MATERIAL_RATE` | 材料不在价格表（如 Ti Gr5） |
| `NO_MACHINE_RATE` | 公差紧于 ±0.02 mm |
| `SPEC_CONFLICT` | 同一零件在不同文件中数量不一致 |
| `DISCOUNT_EXCEPTION` | 客户提出额外折扣申请 |
| `LARGE_QUOTE` | 已报价小计达到或超过 MYR 50,000 |

设计原则：**能确定就算，不能确定就挂起；解决歧义，但把解决过程展示给人看。**

---

## Bedrock 模式（需要可用账号）

使用完整依赖环境（阿里云部署包不含 `boto3`）和具备模型调用权限的 AWS 凭证。以下区域仅为示例，先确认模型可用性。真实调用会向 AWS 发送邮件内容并可能计费，请仅使用虚构数据，按 [regional rates](https://aws.amazon.com/bedrock/pricing/) 估算费用。

```powershell
$env:AWS_REGION = 'ap-southeast-1'
$env:BEDROCK_MODEL_ID = Read-Host '可用模型或推理配置文件 ID'
& $py -m src.main --mode bedrock samples/rfq_email.txt
& $py -m src.main --mode bedrock
```

要求：

- 有权限调用指定模型的 AWS 凭证
- 必须显式设置 `BEDROCK_MODEL_ID`，缺失即报错，**不会静默回退到离线模式**
- 运行后在 `review.json` 的 `usage` 里查看模型、区域、请求 ID、耗时、token 数
- 仅含结构化输入的运行（例如只喂 Excel）**不会调用模型**

> 本次提交未能验证真实调用：AWS 账号在身份验证阶段被暂停，Bedrock 返回
> `ValidationException: Operation not allowed`，AgentCore 拒绝创建资源。
> 已向 AWS 提交申诉，并向 Axrail 申请临时 sandbox 账号。

---

## Qwen 模式（阿里云百炼 DashScope，无需 AWS）

不依赖 AWS、今天就能真实跑通的大模型路径。把 Key 放进 `.env`（已 gitignore，可从 `.env.example` 复制）：

```
DASHSCOPE_API_KEY=sk-你的密钥
QWEN_MODEL_ID=qwen-plus
```

Base URL 固定在 `src/llm.py` 中。CLI 会通过 `src/env.py` 自动加载 `.env`：

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m src.main --mode qwen samples/rfq_email.txt
& $py -m src.main --mode qwen          # 四文件一起跑
```

预期数字与 offline 完全一致（单邮件 74,679.00；四文件 24,329.00，CVR-310 挂起），因为模型只负责从邮件里抽取零件/折扣/交期，定价引擎没变。每次调用都会追加写入 `logs/model_calls/<日期>.jsonl`，记录 provider、model、endpoint、耗时和 token 数；**API key 不写入日志**。缺 `DASHSCOPE_API_KEY` 会直接报错且不生成报价；仅结构化输入（无 `.txt`）不会调用模型。

---

## 已知限制

- 只支持提供的这几种版式；只读工作簿第一个 sheet、第一页幻灯片、PDF 第一页
- 不能保证识别任意邮件版式（样例 CLI 使用编号列表语法）
- 解析或 schema 错误可能导致整批中止
- 客户额外的折扣请求一律转人工，不会自动应用
- 审批是一个"待处理"状态，**不是已签署的决定**；没有审批 UI
- 修订历史是本地工作记录，**不是**带身份认证的审计日志；只有最新修订可编辑
- 没有对外发送能力，产出需人工确认后再发出
- Amazon Bedrock AgentCore 组件尚未部署

---

## 安全提示

- 仓库不包含任何凭证；`access_key/`、`.aws/`、`.env*` 已在 `.gitignore` 中排除
- 若你本地拿到过 AWS 密钥，请确认它没有进入版本历史
