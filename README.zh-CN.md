# CNC 报价 Agent（中文说明）

[三种演示路径和 AWS 验收步骤](docs/aws-runbook.md) · `rehearse.py` 支持 offline、bedrock、agentcore，托管入口仅支持预置样本。另新增了阿里云百炼 DashScope（Qwen）真实调用路径并已验证可用。

把客户发来的询价（RFQ）自动转成一份可审阅的报价单。支持四种输入：邮件正文、
Excel 零件清单、PowerPoint 规格页、PDF 图纸。

**核心设计主张：模型只负责读懂和写顺，价格一律由确定性代码算出。**
LLM 没有任何定价能力，这是刻意的。

> 英文版见 [README.md](README.md)。作业要求所有书面材料为英文，本文档是中文对照版，
> 方便中文读者快速理解；对外提交请以英文版为准。

---

## 当前状态

| 项目 | 状态 |
|---|---|
| 四格式解析（txt / xlsx / pptx / pdf） | ✅ 已验证 |
| 确定性定价引擎（Decimal，两位小数） | ✅ 已验证 |
| 跨文件冲突检测与挂起 | ✅ 已验证 |
| 报价 PDF / 回复邮件 / 内部审查清单 | ✅ 已验证 |
| 单元与集成测试 | ✅ 36 项通过（含模拟 Bedrock 与 Qwen 响应） |
| 真实 Qwen 调用（阿里云百炼 DashScope） | ✅ 已验证（真实调用 + 脱敏调用日志） |
| 真实 Bedrock 调用 | ❌ 未验证（账号被 AWS 暂停） |
| AgentCore（Runtime / Gateway / Memory）部署 | ❌ 未部署（同上） |
| 统一模型调用记录（`logs/model_calls/*.jsonl`） | ✅ 已验证 |

**没有使用任何 mock 冒充线上能力。** 线上部分缺失就是缺失，README 和视频里都如实写明。

---

## 快速开始

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
```

`samples/` 里的四个文件是按截图重建的，不是原始下载件。需要重建时运行
`python make_samples.py`，但不要覆盖你手工改过的样例。

---

## 运行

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
| `src/inputs.py` | 四种文档的原生解析 + 一条窄范围的编号邮件语法 |
| `src/main.py` | 编排：抽取、合并、定价、收集问题、渲染 |
| `src/pricing.py` | 确定性定价，输出 Decimal 轨迹 |
| `src/render.py` | 从同一份快照渲染三份产出 |
| `docs/quotation-agent-spec.md` | 规则 ID、利润率假设、AgentCore 取舍、区域与成本 |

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
| `FIN-A` / `FIN-N` | 阳极氧化 1.50 MYR/件；其他为 0 |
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
| `DISCOUNT_EXCEPTION` | 客户要求的折扣超出政策上限 |
| `LARGE_QUOTE` | 报价总额超过阈值 |

设计原则：**能确定就算，不能确定就挂起；解决歧义，但把解决过程展示给人看。**

---

## Bedrock 模式（需要可用账号）

```powershell
$env:AWS_REGION = 'ap-southeast-1'
$env:BEDROCK_MODEL_ID = Read-Host '可用模型或推理配置文件 ID'
& $py -m src.main --mode bedrock samples/rfq_email.txt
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
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
```

CLI 会通过 `src/env.py` 自动加载 `.env`：

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m src.main --mode qwen samples/rfq_email.txt
& $py -m src.main --mode qwen          # 四文件一起跑
```

预期数字与 offline 完全一致（单邮件 74,679.00；四文件 24,329.00，CVR-310 挂起），因为模型只负责从邮件里抽取零件/折扣/交期，定价引擎没变。每次调用都会追加写入 `logs/model_calls/<日期>.jsonl`，记录 provider、model、endpoint、耗时、token 数和**脱敏**的 key（前 4 位…后 2 位），**完整密钥永不落盘**。缺 `DASHSCOPE_API_KEY` 会直接报错且不生成报价；仅结构化输入（无 `.txt`）不会调用模型。

---

## 已知限制

- 只支持提供的这几种版式；只读工作簿第一个 sheet、第一页幻灯片、PDF 第一页
- 不支持 OCR，也不支持任意自由格式的邮件（邮件解析依赖编号列表）
- 解析或 schema 错误可能导致整批中止
- 客户额外的折扣请求一律转人工，不会自动应用
- 审批是一个"待处理"状态，**不是已签署的决定**；没有审批 UI，也没有修订历史
- 没有对外发送能力，产出需人工确认后再发出
- AgentCore 组件尚未部署

---

## 安全提示

- 仓库不包含任何凭证；`access_key/`、`.aws/`、`.env*` 已在 `.gitignore` 中排除
- 若你本地拿到过 AWS 密钥，请确认它没有进入版本历史
