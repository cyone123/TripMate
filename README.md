# TripMate 智能旅行规划 Agent

这是 AI Agent 驱动的智能旅行规划项目。项目使用 FastAPI、Vue 3、LangChain/LangGraph、SQLite 和 Chroma。

项目中 Checkpointer 负责 Agent 的多轮记忆；SQLite 的 `session_messages` 表负责前端历史展示，避免依赖 LangGraph 内部 `AIMessage.content` 的具体格式。

项目背景、系统架构、功能模块与人工智能技术详见 [项目介绍](./PROJECT_INTRODUCTION.md)。

## 项目结构

```text
backend/    FastAPI、SQLite、Agent、Tool、RAG
frontend/   Vue 3 会话界面、聊天区、行程卡片
```

## 快速运行

先启动后端：

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

再启动前端：

```powershell
cd frontend
npm install
npm run dev
```

浏览器访问 `http://localhost:5173`。

运行前请在 `backend/.env` 配置大模型、Embedding、天气、景点和交通服务；后端健康检查位于 `http://localhost:8000/api/health`。
