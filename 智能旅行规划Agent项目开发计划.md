# TripMate 智能旅行规划 Agent

## 项目开发计划与代码模板设计

> 文档状态：待审批
>
> 目标：先完成一个适合 2～3 小时课堂项目的前后端代码模板，再由学生补全 Agent 关键实现。
>
> 当前阶段：只规划，不开始编写业务代码。

---

## 1. 项目背景

本项目是 AI Agent 课程的综合实践项目，面向具有 Python 基础、但 Web 项目开发经验有限的大一、大二学生。

课程大纲已经覆盖：

- LLM 基础与 API 调用；
- Prompt 和 Context Engineering；
- ReAct、工具调用、短期记忆与 Agent 循环；
- LangChain 的 Model、Messages、Tool、Agent、Memory 和流式输出；
- RAG 与 MCP；
- 综合项目开发与展示。

因此，本项目不追求成为功能完整的旅行平台，而是设计一个能够在课堂上跑通的真实应用闭环：

```text
用户提出旅行需求
        ↓
Agent 通过多轮对话补充信息
        ↓
Agent 调用旅行工具并检索知识库
        ↓
生成结构化旅行计划
        ↓
保存为会话，用户可以继续修改
```

---

## 2. 项目定位

### 2.1 项目名称

TripMate 智能旅行规划助手。

### 2.2 一句话描述

一个支持多轮对话的旅行规划 Agent，能够根据用户的目的地、出行天数、预算和偏好，通过工具调用与 RAG 检索生成并持续修改结构化旅行计划。

### 2.3 目标用户

主要面向希望快速获得旅行建议的普通用户。课堂中不实现真实账号系统，因此默认每个浏览器实例使用一个本地用户空间。

### 2.4 课堂目标

学生完成项目后，应能解释并演示以下内容：

1. Vue 如何调用 FastAPI 接口；
2. FastAPI 如何接收会话消息并返回 Agent 结果；
3. LangChain/LangGraph 如何组织模型、消息、工具和状态；
4. `thread_id` 如何让不同请求属于同一个对话会话；
5. Checkpointer 如何保存多轮消息和 Agent 状态；
6. Agent 何时进行追问、何时调用工具；
7. RAG 如何给模型提供旅行知识；
8. 非结构化模型输出如何转换为前端可渲染的结构化行程；
9. 外部 API 失败时如何切换到 Mock 数据。

---

## 3. 已确定的范围

### 3.1 必做功能

- 创建旅行规划会话；
- 展示会话列表；
- 切换历史会话；
- 发送多轮消息；
- 使用 Checkpointer 持久化 Agent 状态；
- 信息缺失时主动追问；
- 查询天气；
- 查询景点或旅行知识；
- 根据上下文生成旅行计划；
- 对已有计划进行修改；
- 返回结构化行程；
- 在前端展示聊天消息和每日行程卡片；
- 删除会话；
- 提供外部 API 不可用时的 Mock 模式。

### 3.2 非目标

以下功能不进入课堂主线：

- 用户注册、登录和权限控制；
- 多用户数据隔离；
- 在线地图和路线绘制；
- 真实机票、酒店或门票预订；
- 支付功能；
- 实时协作；
- 复杂的后台管理；
- 用户上传文档并动态构建知识库；
- 多 Agent 协作作为必做功能；
- 自己实现完整 MCP Server 协议。

MCP 作为扩展内容：模板可以提供一个已经封装好的 MCP 旅行工具适配器，教师演示其调用过程；学生必做部分仍然采用 LangChain Tool，避免项目范围失控。

---

## 4. 总体技术方案

### 4.1 技术栈

| 层次 | 技术 | 用途 |
|---|---|---|
| 前端 | Vue 3 + Vite | 页面和交互 |
| 前端请求 | Axios 或 `fetch` | 调用后端接口 |
| 前端样式 | 简单 CSS 或轻量组件库 | 行程卡片和聊天布局 |
| 后端 | Python + FastAPI | REST API 和应用入口 |
| 数据校验 | Pydantic | 请求、响应和旅行计划模型 |
| Agent | LangChain + LangGraph | 模型、工具、消息和 Agent 状态 |
| 记忆 | SQLite Checkpointer | 持久化会话状态 |
| 业务数据库 | SQLite | 会话元数据与前端消息展示投影 |
| 向量库 | Chroma | 旅行知识检索 |
| RAG | LangChain Retriever | 文档切分、嵌入和召回 |
| 外部能力 | 天气/景点 API + Mock | Agent 工具调用 |

### 4.2 推荐运行模式

项目提供两种运行模式：

```text
MOCK_MODE=true
    使用本地天气、景点和交通数据，适合课堂环境和离线演示。

MOCK_MODE=false
    调用配置好的真实 API，适合教师演示真实 Agent 能力。
```

大模型 API 默认仍然需要配置；如果课堂网络不稳定，可以额外提供一个 `LLM_MOCK_MODE`，由模板返回固定的演示结果，但该模式不是学生的主任务。

### 4.3 总体架构

```mermaid
flowchart TB
    subgraph FE["Vue 前端"]
        Sidebar["会话侧边栏"]
        Chat["聊天窗口"]
        Plan["行程展示面板"]
        Sidebar --> Chat
        Chat --> Plan
    end

    subgraph API["FastAPI 后端"]
        SessionAPI["会话 API"]
        MessageAPI["消息 API"]
        SessionService["会话服务"]
        AgentService["Agent 服务"]
        SessionAPI --> SessionService
        MessageAPI --> AgentService
    end

    subgraph AGENT["LangChain / LangGraph"]
        Graph["Travel Agent Graph"]
        Prompt["系统提示词"]
        Tools["旅行工具"]
        Retriever["Chroma Retriever"]
        Parser["结构化输出解析"]
        Graph --> Prompt
        Graph --> Tools
        Graph --> Retriever
        Graph --> Parser
    end

    subgraph DATA["SQLite 与 Chroma"]
        Sessions[("sessions")]
        Checkpoints[("SQLite Checkpointer")]
        Knowledge[("Chroma 知识库")]
    end

    FE <--> API
    SessionService <--> Sessions
    AgentService --> Graph
    Graph <--> Checkpoints
    Retriever <--> Knowledge
```

---

## 5. 用户体验设计

### 5.1 页面布局

页面采用三栏或两栏布局，优先保证清晰和易讲解：

```text
┌──────────────┬────────────────────────┬────────────────────┐
│ 会话列表      │ 对话区                  │ 行程区              │
│              │                        │                    │
│ + 新建会话    │ 用户消息                │ 目的地              │
│ 杭州三日游    │ Agent 回复              │ 每日计划            │
│ 成都周末游    │ 追问 / 工具提示          │ 景点、时间、预算     │
│              │ 输入框                  │ 注意事项            │
└──────────────┴────────────────────────┴────────────────────┘
```

在较小屏幕上，行程区可以折叠到聊天区下方。课堂模板不要求学生实现复杂的响应式布局。

### 5.2 典型对话流程

```mermaid
sequenceDiagram
    participant U as 用户
    participant V as Vue
    participant F as FastAPI
    participant A as Travel Agent
    participant C as Checkpointer
    participant T as 旅行工具
    participant R as Chroma

    U->>V: 新建“杭州旅行”会话
    V->>F: POST /api/sessions
    F-->>V: session_id

    U->>V: 想去杭州玩几天
    V->>F: POST /sessions/{id}/messages
    F->>A: thread_id=session_id
    A->>C: 读取历史状态
    A-->>F: 追问出行天数、预算和偏好
    F->>C: 保存本轮状态
    F-->>V: 返回追问

    U->>V: 3 天，预算 4000 元，喜欢人文景点
    V->>F: POST /sessions/{id}/messages
    F->>A: 当前消息 + thread_id
    A->>T: 查询天气和景点
    A->>R: 检索杭州旅行知识
    A-->>F: 结构化旅行计划
    F->>C: 保存消息、工具调用和计划
    F-->>V: 返回行程卡片

    U->>V: 第二天不要去博物馆
    V->>F: POST /sessions/{id}/messages
    F->>A: 同一 thread_id
    A->>C: 恢复已有行程上下文
    A-->>F: 修改后的结构化计划
    F-->>V: 更新行程卡片
```

---

## 6. 后端代码框架规划

### 6.1 目录结构

计划生成如下后端目录：

```text
backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   └── logging.py
│   ├── db/
│   │   ├── database.py
│   │   ├── models.py
│   │   └── init_db.py
│   ├── api/
│   │   ├── health.py
│   │   ├── sessions.py
│   │   └── messages.py
│   ├── schemas/
│   │   ├── session.py
│   │   ├── message.py
│   │   └── itinerary.py
│   ├── services/
│   │   ├── session_service.py
│   │   └── agent_service.py
│   └── agent/
│       ├── checkpointer.py
│       ├── graph.py
│       ├── prompts.py
│       ├── state.py
│       ├── output_parser.py
│       ├── tools/
│       │   ├── weather.py
│       │   ├── attractions.py
│       │   └── transport.py
│       └── rag/
│           ├── documents.py
│           ├── vector_store.py
│           └── retriever.py
├── data/
│   ├── knowledge/
│   │   ├── hangzhou.md
│   │   ├── chengdu.md
│   │   └── travel_tips.md
│   ├── mock/
│   │   ├── weather.json
│   │   ├── attractions.json
│   │   └── transport.json
│   └── .gitkeep
├── tests/
│   ├── test_sessions.py
│   ├── test_tools.py
│   ├── test_rag.py
│   └── test_agent_flow.py
├── .env.example
├── requirements.txt
└── README.md
```

### 6.2 后端模块职责

| 模块 | 职责 | 学生是否主要修改 |
|---|---|---|
| `main.py` | 创建 FastAPI 应用、注册路由和生命周期 | 否 |
| `config.py` | 读取模型、API 和 Mock 配置 | 否，允许学生查看 |
| `database.py` | 创建 SQLite 连接和会话 | 否 |
| `models.py` | 定义 `sessions` 表 | 否或少量练习 |
| `sessions.py` | 新建、查询、删除会话接口 | 否，模板提供 |
| `messages.py` | 接收用户消息并返回 Agent 结果 | 部分修改 |
| `session_service.py` | 会话元数据 CRUD | 否 |
| `agent_service.py` | 连接 API 层和 Agent Graph | 少量修改 |
| `checkpointer.py` | 创建 SQLite Checkpointer | 模板提供，学生阅读 |
| `graph.py` | 创建模型、工具和 Agent Graph | 是，核心 TODO |
| `prompts.py` | 系统提示词和规则 | 是，核心 TODO |
| `state.py` | Agent 状态和消息结构 | 模板提供，可选扩展 |
| `output_parser.py` | 结构化行程解析和兜底 | 部分 TODO |
| `tools/*.py` | 天气、景点、交通工具 | 是，核心 TODO |
| `rag/*.py` | 文档加载、向量化和检索 | 模板提供，学生补充参数 |
| `tests/` | 自动化测试和课堂验证 | 学生运行，部分补充 |

### 6.3 Agent Graph 设计

建议使用一个主 Agent，而不是多个 Agent。主 Agent 具备以下职责：

1. 读取当前会话中的历史消息；
2. 提取目的地、天数、预算和偏好；
3. 判断信息是否完整；
4. 信息不完整时提出一个或多个简洁问题；
5. 信息完整时调用天气、景点或交通工具；
6. 调用旅行知识 Retriever；
7. 生成或修改 `TravelPlan`；
8. 以统一响应格式返回结果。

建议状态包含：

```text
messages       对话消息列表
travel_profile 目的地、天数、预算、同行人、偏好
current_plan   当前结构化旅行计划
response_type  text / question / itinerary
```

### 6.4 Checkpointer 设计

采用 LangGraph Checkpointer，使用 `session_id` 作为 `thread_id`：

```python
config = {
    "configurable": {
        "thread_id": str(session_id)
    }
}
```

模板负责：

- 初始化 SQLite Checkpointer；
- 在应用启动时创建或迁移 Checkpointer 表；
- 在每次 Agent 调用时传入 `thread_id`；
- 在会话删除时清理对应的 checkpoint；
- 提供读取当前 thread 状态的辅助函数。

学生需要理解：

- `thread_id` 就是会话隔离标识；
- 同一个 `thread_id` 代表同一个用户会话；
- 不同 `thread_id` 之间不能共享对话记忆；
- Checkpointer 保存的是 Agent 状态，而不是普通的前端变量。

### 6.5 旅行工具设计

计划提供三个工具接口，课堂必做两个即可：

```text
get_weather(destination, date_range)
    查询目的地天气和出行建议。

search_attractions(destination, category, duration)
    查询适合用户偏好的景点。

estimate_transport(origin, destination, travel_days)
    估算交通方式和费用。
```

每个工具都使用统一适配器：

```mermaid
flowchart LR
    Tool["LangChain Tool"] --> Adapter["Travel API Adapter"]
    Adapter --> Mode{ "MOCK_MODE?" }
    Mode -->|"是"| Mock["本地 JSON 数据"]
    Mode -->|"否"| External["真实外部 API"]
    Mock --> Result["统一工具返回格式"]
    External --> Result
```

这样学生关注 Tool 的输入、输出和 Agent 调用，不会被第三方 API 的认证和异常细节分散注意力。

### 6.6 RAG 设计

知识库使用预置的 Markdown 文档，不要求学生实现上传功能：

```text
data/knowledge/
├── hangzhou.md
├── chengdu.md
└── travel_tips.md
```

初始化流程：

```mermaid
flowchart LR
    A["Markdown 文档"] --> B["文档加载"]
    B --> C["文本切分"]
    C --> D["Embedding"]
    D --> E["Chroma"]
    F["用户问题"] --> G["Retriever"]
    E --> G
    G --> H["相关旅行知识"]
    H --> I["Agent 上下文"]
```

模板提供初始化脚本和默认文档。学生可选择完成以下任务：

- 修改文档内容；
- 调整切分长度和重叠长度；
- 修改 `top_k`；
- 观察是否会影响最终行程质量。

### 6.7 结构化输出

使用 Pydantic 定义统一的 `TravelPlan`：

```text
TravelPlan
├── destination
├── summary
├── travel_days
├── budget_estimate
├── days[]
│   ├── day
│   ├── title
│   ├── items[]
│   │   ├── time
│   │   ├── name
│   │   ├── description
│   │   ├── duration
│   │   └── estimated_cost
│   └── daily_cost
└── tips[]
```

Agent 的最终响应统一为：

```json
{
  "type": "text | question | itinerary",
  "content": "给用户看的简短说明",
  "plan": "TravelPlan 或 null"
}
```

当模型输出不符合结构时，模板提供一次解析修复或降级为普通文本，确保课堂演示不会因为一次格式错误而中断。

---

## 7. API 契约规划

### 7.1 创建会话

```text
POST /api/sessions
```

请求：

```json
{
  "title": "杭州三日游"
}
```

响应：

```json
{
  "id": 1,
  "title": "杭州三日游",
  "destination": null,
  "created_at": "2026-07-18T10:00:00",
  "updated_at": "2026-07-18T10:00:00"
}
```

### 7.2 获取会话列表

```text
GET /api/sessions
```

返回当前本地用户的会话摘要列表，按 `updated_at` 倒序排列。

### 7.3 获取会话状态

```text
GET /api/sessions/{session_id}
```

返回会话元数据和当前 Checkpointer 中可读取的消息摘要。

### 7.4 发送消息

```text
POST /api/sessions/{session_id}/messages
```

请求：

```json
{
  "content": "我想带父母去杭州玩三天，预算四千元，喜欢人文景点"
}
```

响应：

```json
{
  "message_id": "generated-id",
  "type": "question",
  "content": "还想了解一下你的出发城市，以便安排交通。",
  "plan": null,
  "tool_calls": []
}
```

生成计划时：

```json
{
  "message_id": "generated-id",
  "type": "itinerary",
  "content": "我已经为你生成了一份杭州三日旅行计划。",
  "plan": {
    "destination": "杭州",
    "travel_days": 3,
    "budget_estimate": 3600,
    "days": [],
    "tips": []
  },
  "tool_calls": [
    "get_weather",
    "search_attractions"
  ]
}
```

### 7.5 删除会话

```text
DELETE /api/sessions/{session_id}
```

删除业务会话，并清理对应的 Checkpointer thread。

### 7.6 错误响应

统一格式：

```json
{
  "detail": {
    "code": "AGENT_TIMEOUT",
    "message": "Agent 响应超时，请稍后重试。"
  }
}
```

课堂模板至少处理：

- 会话不存在；
- 消息为空；
- 模型 API 未配置；
- 外部工具调用失败；
- Agent 输出格式错误；
- Agent 超时。

---

## 8. 前端代码框架规划

### 8.1 目录结构

```text
frontend/
├── src/
│   ├── main.js
│   ├── App.vue
│   ├── api/
│   │   ├── http.js
│   │   ├── sessions.js
│   │   └── messages.js
│   ├── components/
│   │   ├── SessionSidebar.vue
│   │   ├── ChatPanel.vue
│   │   ├── MessageBubble.vue
│   │   ├── MessageComposer.vue
│   │   ├── ItineraryPanel.vue
│   │   └── ItineraryDayCard.vue
│   ├── composables/
│   │   └── useTravelSession.js
│   ├── views/
│   │   └── TravelWorkspace.vue
│   ├── styles/
│   │   └── main.css
│   └── config.js
├── .env.example
├── package.json
└── README.md
```

### 8.2 前端状态

建议使用 Vue Composition API，不额外引入复杂状态管理库：

```text
sessions       会话列表
activeSession  当前会话
messages       当前会话消息
currentPlan    当前旅行计划
loading        是否正在请求
error          错误信息
```

### 8.3 学生需要完成的前端 TODO

学生侧只安排 2～3 个低风险任务：

1. 补全发送消息方法；
2. 根据响应类型显示普通文本、追问或行程；
3. 完成每日行程卡片的字段绑定。

会话创建、会话切换和删除可以由模板提供完整实现，避免学生将主要时间花在 Vue 工程细节上。

### 8.4 是否实现流式输出

模板可以预留两种实现：

- 默认模式：一次性返回完整 JSON，保证课堂稳定；
- 扩展模式：使用 SSE 返回 Agent 流式事件。

学生必做默认模式，教师演示扩展模式。这样能够覆盖课程中的流式输出，同时不让前后端联调成为主要风险。

---

## 9. 学生 TODO 分层

为了适应不同基础的学生，模板中的任务分为基础任务、进阶任务和挑战任务。

### 9.1 基础任务：必须完成

| 编号 | 任务 | 对应知识 |
|---|---|---|
| B1 | 补全系统提示词 | Prompt / Context |
| B2 | 定义或完善旅行工具 | Tool Calling |
| B3 | 创建 Travel Agent Graph | Agent |
| B4 | 绑定 `thread_id` 和 Checkpointer | Memory |
| B5 | 输出 `TravelPlan` | Structured Output |
| B6 | 在前端渲染行程字段 | Vue 数据绑定 |

### 9.2 进阶任务：时间允许时完成

| 编号 | 任务 | 对应知识 |
|---|---|---|
| A1 | 增加一个交通工具 | Tool |
| A2 | 修改 RAG 文档和召回参数 | RAG |
| A3 | 增加预算校验规则 | Agent / Context |
| A4 | 实现 SSE 流式回复 | Streaming |
| A5 | 增加“重新生成当天行程”按钮 | 多轮对话 |

### 9.3 挑战任务：课后拓展

| 编号 | 任务 | 对应知识 |
|---|---|---|
| C1 | 接入 MCP 旅行工具 | MCP |
| C2 | 增加行程审核节点 | Agent 循环 |
| C3 | 增加行程导出 Markdown | Web 应用扩展 |
| C4 | 增加自动测试和异常重试 | 工程实践 |

### 9.4 TODO 文件设计

模板中的学生任务使用明确标记：

```python
# -STUDENT TODO 1:
# 请为旅行规划 Agent 编写系统提示词。
# 要求：明确追问规则、工具使用规则和输出格式。
```

每个 TODO 旁边提供：

- 任务说明；
- 输入和输出要求；
- 示例；
- 常见错误；
- 可运行的参考答案入口，但默认不直接展开。

---

## 10. 课堂实施计划

总时长按 2～3 小时设计。

### 第 1 阶段：项目导入与运行模板（15 分钟）

- 展示最终效果；
- 解释前后端分离结构；
- 启动后端和前端；
- 创建第一个会话；
- 让学生确认模板可以访问页面和健康检查接口。

### 第 2 阶段：理解会话与 Checkpointer（20 分钟）

- 解释 `session_id` 和 `thread_id` 的关系；
- 演示第一轮提问；
- 演示第二轮修改；
- 关闭或重新请求后恢复会话；
- 查看 SQLite Checkpointer 的作用。

### 第 3 阶段：学生完成 Agent 核心 TODO（45～60 分钟）

学生依次完成：

1. 系统提示词；
2. 天气工具；
3. 景点工具；
4. Agent Graph；
5. TravelPlan 输出模型。

教师提供分阶段检查点：

```text
检查点 1：Agent 能正常回答普通旅行问题。
检查点 2：Agent 能调用至少一个工具。
检查点 3：Agent 能进行追问。
检查点 4：Agent 能生成结构化行程。
检查点 5：同一会话能够修改原有行程。
```

### 第 4 阶段：前端联调（25～35 分钟）

- 发送消息；
- 展示 Agent 回复；
- 切换会话；
- 展示结构化行程；
- 验证刷新后会话仍然存在。

### 第 5 阶段：扩展与展示（20～30 分钟）

学生根据基础完成情况选择：

- 修改提示词风格；
- 增加交通工具；
- 修改知识库；
- 增加流式输出；
- 演示 MCP 适配器。

---

## 11. 测试和验收标准

### 11.1 功能验收

- [ ] 可以创建会话；
- [ ] 可以显示和切换会话列表；
- [ ] 可以发送消息；
- [ ] Agent 能够返回普通文本；
- [ ] 信息缺失时 Agent 能够追问；
- [ ] Agent 至少成功调用一个旅行工具；
- [ ] Agent 能够检索 Chroma 知识库；
- [ ] Agent 能够输出结构化旅行计划；
- [ ] 用户能够在第二轮修改已有计划；
- [ ] 刷新页面后会话记录仍然可恢复；
- [ ] 删除会话后对应 thread 不再出现；
- [ ] Mock 模式下无需外部旅行 API 也能演示。

### 11.2 技术验收

- [ ] 前端和后端可以独立启动；
- [ ] 接口返回统一 JSON 结构；
- [ ] 请求参数和响应结果有 Pydantic 校验；
- [ ] Agent 不在 API 路由中堆叠全部业务逻辑；
- [ ] 工具调用具有清晰的输入输出；
- [ ] 模型 API Key 不写入代码；
- [ ] 外部 API 失败时有错误提示或 Mock 降级；
- [ ] 关键路径有最小化测试。

### 11.3 教学验收

学生展示时至少回答：

1. Agent 如何知道当前属于哪个会话？
2. Checkpointer 保存了什么？
3. Agent 为什么决定调用这个工具？
4. RAG 给模型提供了什么信息？
5. 结构化输出为什么比直接返回 Markdown 更适合前端？
6. 如果外部天气 API 不可用，系统如何继续运行？

---

## 12. 异常处理和课堂兜底

### 12.1 外部 API 不可用

所有旅行工具必须支持 Mock 模式。课堂默认配置：

```env
MOCK_MODE=true
```

教师演示真实 API 时再改为：

```env
MOCK_MODE=false
```

### 12.2 模型输出格式错误

处理顺序：

1. 尝试 Pydantic 解析；
2. 失败后请求模型修复格式；
3. 再失败则返回普通文本，并提示用户重新生成；
4. 后端记录错误日志，不暴露 API Key 或内部堆栈。

### 12.3 Agent 超时

- 设置单次调用超时；
- 返回可理解的错误信息；
- 前端恢复发送按钮；
- 保留用户原始消息，方便重试。

### 12.4 Checkpointer 初始化失败

- 应用启动时进行健康检查；
- 输出明确的数据库路径和权限错误；
- 提供一键初始化脚本；
- 不允许静默退化为仅内存记忆，避免学生误以为持久化已经生效。

---

## 13. 计划生成的交付物

审批后，按以下顺序创建文件：

### 13.1 项目根目录

```text
README.md
.gitignore
docker-compose.yml（可选）
```

### 13.2 后端交付物

- 可启动的 FastAPI 应用；
- SQLite 会话元数据模型；
- SQLite Checkpointer 初始化；
- 会话 CRUD API；
- 消息 API；
- Agent Graph 模板；
- 三个旅行工具模板；
- Chroma 初始化脚本；
- Mock 数据；
- `.env.example`；
- 基础测试。

### 13.3 前端交付物

- 可启动的 Vue 3 应用；
- 会话侧边栏；
- 聊天窗口；
- 消息气泡；
- 行程卡片；
- API 请求封装；
- 加载、错误和空状态；
- 学生 TODO 标记。

### 13.4 教学配套交付物

- 学生任务说明；
- 教师参考答案；
- 启动说明；
- API 调试示例；
- 课堂检查点；
- 常见错误排查表；
- 项目展示评分表。

---

## 14. 实施顺序

代码实现严格按以下顺序进行：

```mermaid
flowchart LR
    A["项目脚手架"] --> B["SQLite 会话表"]
    B --> C["Checkpointer"]
    C --> D["Agent Graph"]
    D --> E["工具与 RAG"]
    E --> F["消息 API"]
    F --> G["Vue 会话界面"]
    G --> H["行程展示"]
    H --> I["Mock 与错误处理"]
    I --> J["测试与教学文档"]
```

### 阶段一：基础脚手架

- 创建 `backend` 和 `frontend`；
- 配置启动命令；
- 配置环境变量；
- 增加健康检查接口；
- 确认前后端可以独立运行。

### 阶段二：数据库和会话管理

- 创建 `sessions` 表；
- 实现会话创建、列表、详情和删除；
- 完成 SQLite Checkpointer 初始化；
- 验证不同 `thread_id` 互不干扰。

### 阶段三：Agent 核心

- 定义 Agent 状态；
- 接入模型；
- 编写系统提示词模板；
- 注册工具；
- 接入 Checkpointer；
- 完成结构化输出和错误兜底。

### 阶段四：RAG 和旅行工具

- 准备旅行 Markdown 知识库；
- 初始化 Chroma；
- 实现检索工具；
- 实现天气、景点和交通适配器；
- 实现 Mock 模式。

### 阶段五：消息 API

- 接收会话消息；
- 注入正确的 `thread_id`；
- 调用 Agent；
- 返回统一响应；
- 处理异常和超时。

### 阶段六：Vue 前端

- 实现会话列表；
- 实现聊天窗口；
- 实现消息发送；
- 实现行程卡片；
- 实现刷新恢复和删除会话。

### 阶段七：验证和教学包装

- 运行基础测试；
- 使用 Mock 模式进行完整演示；
- 编写学生 TODO 说明；
- 编写教师参考实现；
- 编写课堂操作手册；
- 编写评分标准。

---

## 15. 风险控制

| 风险 | 影响 | 应对方式 |
|---|---|---|
| 外部旅行 API 不稳定 | 工具调用失败 | 默认 Mock 模式，真实 API 作为演示 |
| 模型输出不符合 JSON | 行程无法渲染 | Pydantic 解析、修复和普通文本降级 |
| 学生不了解异步代码 | 后端难以调试 | 模板封装生命周期和数据库细节 |
| Vue 联调耗时 | Agent 任务无法完成 | 前端只保留少量 TODO |
| Checkpointer 版本差异 | 启动失败 | 固定依赖版本并封装初始化代码 |
| RAG 初始化耗时 | 首次启动慢 | 提供初始化脚本和预置说明 |
| API Key 配置错误 | 模型无法调用 | `.env.example` 和启动前检查 |
| 学生任务过多 | 无法在课堂完成 | 基础、进阶、挑战三级分层 |

---

## 16. 项目评分建议

总分 100 分：

| 评分项 | 分值 | 说明 |
|---|---:|---|
| Agent 基本运行 | 20 | 能正常处理旅行问题 |
| 多轮对话与记忆 | 20 | 能连续理解和修改需求 |
| 工具调用 | 15 | 至少实现并成功调用两个工具 |
| RAG | 15 | 能检索知识库并影响回答 |
| 结构化输出 | 10 | 行程可被前端稳定渲染 |
| 前后端联调 | 10 | 会话、消息和页面正常工作 |
| 异常与 Mock 模式 | 5 | 外部服务失败时可继续演示 |
| 展示与讲解 | 5 | 能说明 Agent、Memory、Tool、RAG 的作用 |

进阶功能不作为基础运行的硬性门槛，可以用于优秀项目加分：

- SSE 流式输出；
- MCP 工具接入；
- 行程审核节点；
- 行程导出；
- 自动化测试。

---

## 17. 本计划审批后的下一步

得到审批后，开始编写项目代码框架，顺序如下：

1. 创建目录和启动配置；
2. 实现后端基础 API；
3. 接入 SQLite 会话表和 Checkpointer；
4. 编写 Agent、工具和 RAG 模板；
5. 实现消息接口；
6. 创建 Vue 页面和组件；
7. 添加学生 TODO 和教师参考实现；
8. 运行测试和手动演示；
9. 完善 README、课堂说明和评分材料。

在计划获批前，不创建业务代码、不安装额外依赖、不调用外部 API。
