# AgentCore 后端演示

在项目根目录用 `python build_aliyun.py` 构建（需要 uv），仅上传 `dist/quotation-agent-py312.zip`。目标：Linux x86_64、glibc 2.28+、Python 3.12。不能用于 ARM。不要上传工作区、`.env` 或 Windows 虚拟环境。

- 启动 `python aliyun_server.py`，端口 8080，GET `/healthz`。
- Chat Completions：POST `/openai/v1/chat/completions`。仅在限制访问的调试环境使用，服务自身没有入站认证。不要公开匿名访问。
- 首次可设置 `RUNTIME_MODE=offline`，在线调试发送单个字母 `C`，确认报价与审核结果。无网页，不需要访问根路径。
- 模型联调：设置 `RUNTIME_MODE=qwen` 和 `QWEN_MODEL_ID=qwen4-max`，通过平台安全注入 `DASHSCOPE_API_KEY`。直接请求百炼中国内地端点，不经过控制台模型连接。发送 C 或 A 会发送样例邮件并可能计费。检查 review 的 usage，不要把离线结果当作模型推理。仅使用获准上云的样例。
- A 邮件，B 表格与幻灯片，C 全套，D 图纸，E 干净邮件，F 完整图纸。只读取最后一条用户消息，无会话持久化。返回回复邮件和内部审核 JSON，不面向客户。SSE 在计算完成后整段发送。PDF 只在计算期间生成，不提供下载。
- 本地工作台（`server.py`）另有修订会话：`session_id` + `supplements` 可生成 R2、R3 并回看历史。云端聊天适配器不提供该能力，两者共用业务代码但不是同一接口。
- 本地网页继续用 `python server.py`，与云端入口共用业务代码但不是同一接口。两个入口都使用 8080，不能在同一主机同端口同时启动。
