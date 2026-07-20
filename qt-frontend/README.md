# TripMate Qt Frontend

TripMate 的独立 PyQt5 桌面工作台。它只通过公开的 FastAPI `/api` 接口访问同一个后端，因此可以与 Vue 前端同时使用同一组会话和历史数据。

## 环境要求

- Windows 10/11、macOS 或 Linux；
- Python 3.10 至 3.12（PyQt5 和 PyQt-Fluent-Widgets 当前不支持 Python 3.13）；
- 已按仓库根目录的说明启动 TripMate FastAPI 后端。

## 安装与启动

```powershell
cd qt-frontend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m tripmate_qt
```

也可以使用 `./run.ps1` 启动。默认后端地址为 `http://localhost:8000/api`。桌面端不会自行启动或停止 FastAPI 服务。

## 配置

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `TRIPMATE_API_BASE_URL` | `http://localhost:8000/api` | FastAPI API 根路径，末尾 `/` 会自动移除。 |
| `TRIPMATE_REQUEST_TIMEOUT_MS` | `90000` | 单请求超时，Agent 请求通常较慢。 |
| `TRIPMATE_THEME` | `system` | `system`、`light` 或 `dark`。 |

API Key、模型与向量库配置仍只放在 `backend/.env`。桌面端不读取数据库或后端模块。

## 使用方式

- 点击“新建旅行计划”创建会话；点击会话加载历史和最新行程。
- 输入旅行需求后按 `Enter` 发送，按 `Shift+Enter` 换行。单条消息最多 4000 字符。
- 发送期间会禁用会改变会话上下文的操作；若 Agent 失败，会重新同步历史，避免遗漏服务端已保存的用户消息。
- 后端离线时仍可打开窗口，点击“重新连接”即可恢复。
- 删除会话需要确认。删除当前或最后一个会话后，客户端会按后端状态自动选择或创建会话。

## 开发与验证

```powershell
cd qt-frontend
$env:QT_QPA_PLATFORM = "offscreen"
pytest -q
```

完整回归还应从仓库根目录分别执行：

```powershell
cd backend; pytest -q
cd frontend; npm run build
```

真实 Agent 集成依赖后端的外部凭据，不进入 Qt 的确定性测试。手工验收时，可同时启动 Vue 与 Qt，分别刷新会话列表确认数据一致。

## 故障排查

- **显示后端离线**：确认 `uvicorn app.main:app --reload --port 8000` 正在运行，并检查 `TRIPMATE_API_BASE_URL`。
- **安装 PyQt5 失败**：确认当前解释器是 Python 3.10-3.12；Python 3.13 尚未被本项目的 Qt 依赖支持。
- **Agent 请求超时**：检查后端模型、Embedding、旅行服务和 Chroma 配置；必要时提高 `TRIPMATE_REQUEST_TIMEOUT_MS`。
