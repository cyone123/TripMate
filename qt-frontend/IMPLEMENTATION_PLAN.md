# TripMate PyQt5 前端实现计划

> 状态：方案草案，供正式实现前评审  
> 目标目录：`qt-frontend/`  
> 技术栈：Python 3.10+、PyQt5、PyQt-Fluent-Widgets、Qt Network  
> 后端基线：现有 `backend/` FastAPI 服务，默认地址 `http://localhost:8000/api`

## 1. 目标与边界

### 1.1 目标

在不破坏现有 Vue 前端的前提下，新增一个可独立启动的桌面端，实现当前 Web 工作台的完整功能：

- 检测后端健康状态；
- 加载、创建、切换和删除旅行会话；
- 加载会话历史消息；
- 发送旅行需求并展示 Agent 的 `text`、`question`、`itinerary` 三类响应；
- 展示最新结构化行程，包括摘要、每日安排、时间、时长、费用和提示；
- 正确处理初始化、加载、空数据、网络失败、后端错误和重试；
- 支持系统浅色/深色主题、高 DPI 和常用键盘操作；
- Qt 与 Vue 可同时使用同一个后端、同一组会话数据。

### 1.2 非目标

本次不做以下改动：

- 不将 FastAPI、Agent 或数据库嵌入 Qt 进程；
- 不修改 LangGraph 的 `thread_id`、Checkpointer 或消息投影逻辑；
- 不替换或移除 `frontend/`；
- 不直接访问 `tripmate.db`、`checkpoints.db` 或 Chroma；
- 不扩展后端字段或新增业务接口；
- 不在第一版加入用户登录、地图、行程导出、附件或流式响应。

## 2. 现有项目结论

### 2.1 当前前端功能基线

Vue 前端由 `TravelWorkspace.vue` 组合三个主要区域：会话侧栏、对话区和行程区。`useTravelSession.js` 是当前行为基线：

1. 启动时加载会话；没有会话时自动创建一个默认会话。
2. 选择会话后加载其历史，并从后往前找到最近一个带 `plan` 的消息作为当前行程。
3. 发送时先显示本地用户消息，等待期间禁止重复发送。
4. 成功后追加助手消息；响应带 `plan` 时更新行程；随后刷新会话列表。
5. 删除当前会话后自动选择剩余的第一个会话；没有剩余会话时自动新建。
6. Agent 响应失败时展示后端错误。

Qt 第一版应达到以上行为等价，并补齐桌面端必要的删除确认、后端离线提示和请求竞态保护。

### 2.2 后端接口契约

Qt 只通过以下公开 HTTP 接口访问后端：

| 能力 | 方法与路径 | 请求 | 成功响应 | Qt 行为 |
|---|---|---|---|---|
| 健康检查 | `GET /api/health` | 无 | `{status, service, checkpointer}` | 显示在线状态，允许重新连接 |
| 会话列表 | `GET /api/sessions` | 无 | `SessionResponse[]` | 按后端顺序展示 |
| 创建会话 | `POST /api/sessions` | `{title}` | `201 SessionResponse` | 插入列表并选中 |
| 会话详情 | `GET /api/sessions/{id}` | 无 | `SessionDetail` | 第一版保留客户端能力，按需使用 |
| 删除会话 | `DELETE /api/sessions/{id}` | 无 | `204` | 删除后选择或创建会话 |
| 消息历史 | `GET /api/sessions/{id}/messages` | 无 | `HistoryMessage[]` | 重建消息区与最新行程 |
| 发送消息 | `POST /api/sessions/{id}/messages` | `{content}` | `MessageResponse` | 追加助手消息并更新行程 |

核心数据结构：

```text
SessionResponse
  id: int
  title: str
  destination: str | null
  created_at: ISO datetime
  updated_at: ISO datetime

HistoryMessage
  id: str
  role: str
  content: str
  response_type: str | null
  plan: TravelPlan | null

MessageResponse
  type: "text" | "question" | "itinerary"
  content: str
  plan: TravelPlan | null
  tool_calls: str[]
  message_id: str
  session_id: int

TravelPlan
  destination: str
  summary: str
  travel_days: int
  budget_estimate: int
  days: ItineraryDay[]
  tips: str[]

ItineraryDay
  day: int
  title: str
  items: ItineraryItem[]
  daily_cost: int

ItineraryItem
  time: str
  name: str
  description: str
  duration: str
  estimated_cost: int
```

### 2.3 必须尊重的后端语义

- `session_messages` 是 UI 历史的来源，Qt 不能依赖 LangGraph 内部消息格式。
- `session_id` 就是 LangGraph `thread_id` 的来源；Qt 只传 URL 中的会话 ID，不能生成或硬编码 `thread_id`。
- 删除会话会同时清理 Checkpointer，桌面端不能绕过删除接口。
- 历史接口最多返回后端配置允许的最近消息，Qt 不自行假定完整无限历史。
- 发送接口是非流式请求，Agent 处理期间连接可能持续约 60 秒。
- 后端可能返回 `detail.message`、字符串 `detail` 或非 JSON 错误体，客户端都要转为可读错误。
- 后端在调用 Agent 前已保存用户消息；如果 Agent 后续失败，刷新历史时该消息仍可能存在。Qt 失败后应重新同步历史，避免本地状态与后端不一致。

## 3. 总体架构

### 3.1 进程关系

```text
                     +----------------------+
Vue frontend  ------>|                      |
http://localhost:5173|  FastAPI /api :8000  |----> Agent / Tools / RAG
                     |                      |----> SQLite / Checkpointer
Qt frontend  ------->|                      |
desktop process      +----------------------+
```

两个前端都是无特权 HTTP 客户端。Qt 不自动启动或关闭后端，避免与开发者正在运行的 `uvicorn --reload`、Vue 或其他 Qt 实例争用端口。启动页提供明确的离线状态和“重新连接”操作。

### 3.2 分层

```text
Presentation
  MainWindow / SessionPane / ChatPane / ItineraryPane / dialogs
           |
Application
  TravelSessionController：状态、命令、请求编排、竞态保护
           |
Infrastructure
  ApiClient：QNetworkAccessManager、JSON、超时、错误规范化
           |
Domain
  Session / Message / TravelPlan 等不可变数据模型与解析器
```

约束：Widget 不直接拼 URL，不直接解析任意 JSON；`ApiClient` 不操作界面；Controller 是唯一的页面状态来源。

### 3.3 建议目录

```text
qt-frontend/
├── README.md
├── IMPLEMENTATION_PLAN.md
├── requirements.txt
├── pyproject.toml
├── .env.example
├── run.ps1
├── tripmate_qt/
│   ├── __init__.py
│   ├── __main__.py
│   ├── app.py
│   ├── config.py
│   ├── api/
│   │   ├── client.py
│   │   └── errors.py
│   ├── domain/
│   │   └── models.py
│   ├── controllers/
│   │   └── travel_session.py
│   ├── views/
│   │   ├── main_window.py
│   │   ├── session_pane.py
│   │   ├── chat_pane.py
│   │   ├── itinerary_pane.py
│   │   └── states.py
│   ├── widgets/
│   │   ├── message_bubble.py
│   │   ├── message_composer.py
│   │   ├── itinerary_day_card.py
│   │   └── session_item.py
│   └── resources/
│       └── resources.qrc
└── tests/
    ├── conftest.py
    ├── test_models.py
    ├── test_api_client.py
    ├── test_session_controller.py
    └── test_ui_smoke.py
```

第一版不放入自绘 SVG 图标；优先使用 PyQt-Fluent-Widgets 自带 `FluentIcon`，保证风格与缩放一致。

## 4. 技术选型

### 4.1 依赖

- `PyQt5`：桌面 UI 和 Qt Network；
- `PyQt-Fluent-Widgets`：Fluent 窗口、按钮、输入框、InfoBar、MessageBox、ProgressRing、主题和图标；
- `pytest`、`pytest-qt`：模型、控制器和 Widget 测试；
- 开发工具建议使用 `ruff`，但不将其作为运行时依赖。

使用 `QNetworkAccessManager` 完成异步 HTTP，不引入同步 `requests`，也不为每次请求创建线程。这样网络等待不会阻塞 UI 事件循环，退出时也更容易统一取消未完成请求。

依赖版本在实现时锁定兼容区间，并在 Windows 10/11、Python 3.10-3.12 至少各验证一个环境。PyQt5 与 PyQt-Fluent-Widgets 的分发许可证需在发布二进制前再次确认。

### 4.2 配置

环境变量建议使用：

```env
TRIPMATE_API_BASE_URL=http://localhost:8000/api
TRIPMATE_REQUEST_TIMEOUT_MS=90000
TRIPMATE_THEME=system
```

配置优先级：环境变量 > `qt-frontend/.env` > 默认值。API 地址统一去除末尾 `/`。API Key 仍只放在 `backend/.env`，绝不进入桌面客户端。

## 5. UI/UX 方案

### 5.1 视觉方向

界面采用克制的 Windows 11 Fluent 工作台风格，而不是网页式大卡片：

- 使用 `FluentWindow`/`MSFluentWindow`、Segoe UI、系统主题和 Windows 强调色；
- Windows 11 可启用 Mica，其他环境回退为不透明中性色背景；
- 背景以浅灰/深灰中性色为主，蓝色作为主要操作色，橙色仅用于费用和少量旅行信息强调；
- 圆角控制在 4-8 px，阴影轻量；不使用装饰性光球或大面积渐变；
- 浅色和深色模式均保证正文对比度不低于 4.5:1；
- 图标按钮必须有 Tooltip 和可见键盘焦点。

### 5.2 主窗口布局

桌面默认三栏，由 `QSplitter` 支持拖拽调整：

```text
+----------------------+--------------------------------+----------------------------+
| TripMate / 会话      | 当前会话 / 对话                | 目的地 / 行程              |
| [ + 新建旅行计划 ]   |                                | 摘要、天数、预算           |
|                      | 消息滚动区                     | 每日时间线                 |
| 会话列表             |                                | 出行提示                   |
|                      | [ 多行输入框           ][发送] |                            |
| 后端连接状态         |                                |                            |
+----------------------+--------------------------------+----------------------------+
```

- 建议初始窗口 `1440 x 900`，最小窗口 `960 x 640`；
- 会话栏建议 240-300 px；对话区优先获得剩余空间；行程栏建议 360-480 px；
- 窄窗口下允许通过工具按钮收起会话栏或行程栏，而不是压缩文本到不可读；
- 消息和行程各自独立滚动，输入区固定在对话栏底部；
- 所有动态内容使用稳定的最小尺寸，加载状态不改变三栏布局。

### 5.3 交互规则

- `Enter` 发送，`Shift+Enter` 换行；空白输入不可发送；最大 4000 字符；
- 发送期间只禁用会改变当前会话上下文的操作，并显示 ProgressRing/“正在整理你的旅程”；
- 新建会话默认标题为“新的旅行计划”；后续可预留自定义标题对话框，但不能假装后端支持重命名；
- 删除会话必须二次确认，文案包含会话名；
- 会话条目显示标题、目的地和选中状态，长文本省略并通过 Tooltip 查看完整内容；
- `question` 响应显示“正在了解你的偏好”；`itinerary` 显示“行程已生成/已更新”；不能只靠颜色区分；
- 纯文本按原始换行展示，不在第一版执行 HTML 或 Markdown；
- 行程缺少可选内容时优雅降级：空 `items` 显示“当天暂无详细安排”，费用为 0 时显示“未估算”，不显示错误占位符；
- 网络错误使用顶部 `InfoBar`，详细错误可复制；删除成功等轻量反馈自动消失；
- 后端离线时保留窗口和重试按钮，不自动创建会话。

### 5.4 启动与空状态

启动状态顺序：

```text
检查健康状态
  -> 在线：加载会话
       -> 有会话：选择第一项并加载历史
       -> 无会话：创建默认会话并加载历史
  -> 离线：显示连接说明和重新连接按钮
```

空对话保留两个与 Vue 一致的快速建议。空行程只说明“行程会出现在这里”，不显示模拟数据。

## 6. 状态与异步设计

### 6.1 Controller 状态

`TravelSessionController` 至少维护：

```text
connection_state: checking | online | offline
sessions: list[Session]
active_session_id: int | None
messages: list[Message]
current_plan: TravelPlan | None
booting: bool
sending: bool
session_operation_pending: bool
error: ClientError | None
```

由 Controller 发射细粒度 Qt signals，界面只订阅状态和发送命令。

### 6.2 竞态与一致性

- 每次加载历史附带递增 `selection_generation`；旧会话的迟到响应不得覆盖当前会话。
- 发送请求记录提交时的 `session_id`；只有仍处于该会话时才直接追加到当前视图。
- 发送期间默认禁止切换、删除和新建，避免响应归属不清；窗口关闭仍允许取消网络请求。
- 刷新会话列表时按 ID 合并，保持当前选择，不依赖列表索引。
- 创建成功但历史加载失败时保留已创建会话，并提供重试，不重复创建。
- 删除返回 404 时视为服务端已删除，仍从本地列表移除并刷新。
- 发送失败后调用一次历史同步，因为服务端可能已经持久化用户消息；同步失败时保留明确的“状态可能不同步”提示。
- 当前行程始终从当前会话历史中最后一个非空 `plan` 推导；新响应没有 `plan` 时保留已有行程。

### 6.3 网络错误模型

`ClientError` 统一包含：

- `kind`：`offline | timeout | http | invalid_payload | cancelled`；
- `message`：面向用户的中文说明；
- `status_code`：可选 HTTP 状态；
- `server_code`：如 `SESSION_NOT_FOUND`、`AGENT_ERROR`；
- `request_id`/上下文：仅用于诊断，不记录敏感信息。

日志记录方法、路径模板、状态码和耗时，不记录 API Key，也不完整记录用户消息或 Agent 长文本。

## 7. 分阶段实施

### 阶段 0：基线冻结

- 运行现有后端确定性测试；
- 运行 Vue `npm run build`；
- 记录现有 API 样例和错误格式；
- 不修改带 `STUDENT TODO` 的现有文件。

验收：改动前后端和 Vue 基线均可复现。

### 阶段 1：工程骨架与配置

- 建立包结构、依赖、入口、日志和 `.env.example`；
- 初始化 QApplication、Fluent 主题、高 DPI 属性和全局异常处理；
- 添加 `README.md`、`run.ps1` 和开发命令。

验收：`python -m tripmate_qt` 可显示主窗口；后端离线时不崩溃。

### 阶段 2：领域模型与 API 客户端

- 实现数据模型和防御性 JSON 解析；
- 实现七个 API 方法、超时、取消、204 和错误解析；
- 用本地假 HTTP 服务或替身回复做确定性测试，不连接真实 Agent。

验收：接口成功、404、502、超时、非 JSON 和非法字段均有测试。

### 阶段 3：会话状态控制器

- 实现初始化、自动创建、选择、创建、删除和刷新；
- 实现 selection generation、busy 状态和失败恢复；
- 用 FakeApiClient 对状态转换做单元测试。

验收：快速切换的迟到响应不会污染当前会话；删除当前/非当前/最后一个会话均正确。

### 阶段 4：Fluent 主界面与会话栏

- 构建三栏 `QSplitter`、标题栏、连接状态和窗口尺寸持久化；
- 实现会话列表、新建按钮、删除确认、空状态和键盘焦点；
- 完成浅色、深色及高 DPI 初测。

验收：窗口缩放无重叠、无水平溢出，鼠标和键盘均可完成会话操作。

### 阶段 5：对话链路

- 实现消息气泡、响应类型标签、自动滚动和输入器；
- 实现乐观用户消息、发送等待、错误同步和重复发送保护；
- 增加快速建议与复制消息能力。

验收：文本、追问、Agent 错误和长消息均能稳定展示；UI 线程始终可响应。

### 阶段 6：行程渲染

- 实现目的地、摘要、天数、预算、每日卡片、时间线、费用和 tips；
- 对空字段、长字段、0 费用、空天数列表做容错；
- 切换会话时严格重建最新行程。

验收：后端完整及最小合法 `TravelPlan` 都能显示，不出现跨会话行程。

### 阶段 7：集成验证与文档

- 对真实 FastAPI 完成健康、CRUD、历史和发送集成测试；
- 同时启动 Vue 和 Qt，验证两端创建的会话互相刷新后可见；
- 再次运行后端测试和 Vue build；
- 补充安装、配置、启动、故障排查和测试说明。

验收：见第 8 节矩阵，所有阻断项通过。

## 8. 测试与验收矩阵

| 场景 | 预期结果 | 层级 |
|---|---|---|
| 后端离线启动 | 主窗口可用，显示离线和重试 | UI/集成 |
| 首次启动无会话 | 自动创建并选中默认会话 | Controller/集成 |
| 已有多个会话 | 按更新时间加载，首项历史正确 | Controller/集成 |
| 快速重复选会话 | 迟到响应不覆盖当前页 | Controller |
| 发送空白/超长文本 | 本地拦截并给出明确提示 | Widget |
| 发送普通文本 | 用户/助手消息各出现一次 | 集成 |
| Agent 追问 | 显示 `question` 文本标签 | Widget/集成 |
| Agent 返回行程 | 行程栏完整更新 | 模型/Widget/集成 |
| 发送 502 | 显示服务端消息并重载历史 | Controller/集成 |
| 切换到无行程会话 | 清空旧行程，展示空状态 | Controller |
| 历史含多个计划 | 选取最后一个非空计划 | Controller |
| 删除非当前会话 | 当前视图不变 | Controller |
| 删除当前会话 | 选择下一会话或自动创建 | Controller/集成 |
| 删除最后一个会话 | 自动创建且不会重复创建 | Controller/集成 |
| 服务端返回 204 | 不尝试解析 JSON | API |
| 非 JSON/非法 JSON 响应 | 转换为稳定的客户端错误 | API |
| 浅色/深色切换 | 文本、边界和焦点清晰 | UI |
| 125%/150% DPI | 无裁切、重叠和图标模糊 | UI |
| Qt 与 Vue 同时连接 | 两端刷新后数据一致，互不影响 | 集成 |
| 关闭含进行中请求的窗口 | 请求被清理，无悬挂异常 | UI/集成 |

自动化命令草案：

```powershell
# Qt 单元与离屏 UI 测试
cd qt-frontend
pytest -q

# 原有后端回归
cd ../backend
pytest -q

# 原有 Vue 回归
cd ../frontend
npm run build
```

UI 测试在 CI 中设置 `QT_QPA_PLATFORM=offscreen`。真实 Agent 测试不进入确定性测试套件，只作为配置好凭据后的人工集成验收。

## 9. 风险与处理

| 风险 | 影响 | 处理 |
|---|---|---|
| Agent POST 时间较长 | 用户误以为卡死或重复提交 | 异步 QNetwork、进度状态、90 秒客户端超时 |
| 请求迟到产生跨会话污染 | 消息或行程显示错误 | generation token、请求绑定 session ID |
| Agent 失败前用户消息已入库 | 本地回滚后与历史不一致 | 失败后强制同步当前会话历史 |
| 后端结构未来增加字段 | 客户端解析失败 | 忽略未知字段，对可选显示字段做默认值 |
| 后端删除或字段类型发生破坏性变化 | 功能中断 | API 模型测试和集成契约测试 |
| Fluent/Mica 平台差异 | 非 Win11 显示异常 | 功能与装饰解耦，Mica 失败时回退普通背景 |
| 两个前端不会实时互推 | 一端无法立即看到另一端改动 | 明确“刷新后同步”；第一版不虚构实时能力 |
| PyQt5/Fluent 许可证 | 二进制分发受限 | 打包发布前完成许可证审查 |

## 10. 完成定义

只有同时满足以下条件，Qt 前端任务才算完成：

1. `qt-frontend/` 可按 README 在全新虚拟环境中安装并启动。
2. 第 2.2 节的所有接口均通过公共 HTTP API 正常工作。
3. 会话、消息和行程功能达到现有 Vue 行为等价，并通过第 8 节阻断场景。
4. Qt 端没有直接数据库访问、后端模块导入、硬编码会话 ID 或凭据。
5. Qt 与 Vue 可同时连接同一后端，刷新后看到一致的持久化数据。
6. `backend pytest -q` 和 `frontend npm run build` 继续通过。
7. 浅色/深色、高 DPI、长文本、离线和 Agent 失败状态均完成视觉检查。
8. 现有 `STUDENT TODO` 注释保持原样，未为 Qt 功能进行无关后端或 Vue 重构。

## 11. 推荐实施顺序结论

优先完成“模型/API -> Controller 状态机 -> UI”的纵向链路，而不是先堆叠页面。首个可用里程碑应覆盖：离线启动、会话加载、发送一条消息、恢复历史、显示一个完整行程。其后再完善主题、快捷操作和视觉细节。这个顺序能最早验证 Qt 异步模型与现有非流式 Agent 接口是否可靠，也是保证 Vue 与 Qt 并存的最低风险路径。
