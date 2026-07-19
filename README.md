# TripMate 智能旅行规划 Agent

这是 AI Agent 综合实践课的前后端分离项目模板。项目使用 FastAPI、Vue 3、LangChain/LangGraph、SQLite 和 Chroma，学生主要补全 Agent 的 Prompt、Tool、Graph 和结构化输出相关内容。

学生请先阅读：[学生项目说明文档](./学生项目说明文档.md)。

教师参考答案见：[学生项目任务参考答案](./学生项目任务参考答案.md)。

项目中 Checkpointer 负责 Agent 的多轮记忆；SQLite 的 `session_messages` 表负责前端历史展示，避免依赖 LangGraph 内部 `AIMessage.content` 的具体格式。

## 项目结构

```text
backend/    FastAPI、SQLite、Agent、Tool、RAG
frontend/   Vue 3 会话界面、聊天区、行程卡片
```

<!--
STUDENT TODO 0 (必做)：先完成项目启动和结构阅读。
请按学生项目说明文档启动 backend 和 frontend，访问 /api/health，完成一次创建会话、发送消息、刷新页面和切换会话的操作。
完成后，你应该能够指出 Vue、FastAPI、Agent、Tool、RAG 和 Checkpointer 分别位于哪些目录。
-->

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

## 学生核心任务

1. 修改 `backend/app/agent/prompts.py`；
2. 理解并扩展 `backend/app/agent/tools/`；
3. 修改 `backend/app/agent/graph.py` 的 Agent 配置；
4. 调整 `TravelPlan` 结构化输出；
5. 在 Vue 中扩展消息状态或行程卡片。

详细设计、课堂流程、评分标准和实施顺序见：[智能旅行规划Agent项目开发计划.md](./智能旅行规划Agent项目开发计划.md)。
