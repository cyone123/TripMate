# TripMate 后端

## 启动

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

默认 `MOCK_MODE=true`，不需要天气、景点等外部 API。配置 `OPENAI_API_KEY` 并关闭 Mock 后，Agent 可以切换到真实模型。

## 学生 TODO

核心任务位于：

- `app/agent/prompts.py`
- `app/agent/graph.py`
- `app/agent/tools/`
- `app/schemas/itinerary.py`

教师参考实现已经保留，学生可以先阅读 TODO 注释，再尝试修改提示词、工具和行程输出。
