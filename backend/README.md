# TripMate 后端

完整的项目背景、代码结构、学生任务和验收标准见：[学生项目说明文档](../学生项目说明文档.md)。

## 启动

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

Agent、Embedding、天气、景点和交通工具均使用真实服务。启动前请配置以下环境变量：

```env
OPENAI_API_KEY=...
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_API_KEY=...
EMBEDDING_BASE_URL=
TRAVEL_API_KEY=...
WEATHER_API_URL=https://restapi.amap.com/v3/weather/weatherInfo
ATTRACTIONS_API_URL=https://restapi.amap.com/v5/place/text
TRANSPORT_API_URL=https://restapi.amap.com/v5/direction/driving
```

`TRAVEL_API_KEY` 是高德 Web 服务 Key。三个 URL 分别指向高德天气、POI 搜索和驾车路径规划接口；交通工具还会在同一高德域名下调用 `/v3/geocode/geo`，把 Agent 提供的地点名称转换成路径规划所需的坐标。

Agent 注册 `retrieve_travel_knowledge` Tool。模型决定调用该工具后，Chroma 返回的文档会作为 `ToolMessage` 追加到当前 Agent 状态，模型再基于历史消息和检索结果生成最终回答。

## 日志

日志默认输出到终端，使用 `LOG_LEVEL` 控制级别：

```env
LOG_LEVEL=INFO
```

课堂中可以重点观察这些事件标签：

```text
[AGENT_INPUT]                 用户输入和 thread_id
[AGENT_DECISION]              Agent 追问、生成或修改计划的决策
[AGENT_RAW_OUTPUT]            模型/Graph 原始返回结构
[AGENT_OUTPUT]                规范化后的响应类型、工具和耗时
[TOOL_CALL] / [TOOL_RESULT]   工具参数和结果摘要
[RAG_SEARCH] / [RAG_RETRIEVE_CONTEXT]
                               检索问题、命中文档和上下文长度
[CHECKPOINT_READY] / [CHECKPOINT_CLOSED]
                               SQLite Checkpointer 生命周期
```

日志会自动截断长文本，不打印 API Key。若要课堂上观察更多底层细节，可以设置 `LOG_LEVEL=DEBUG`。

## 学生 TODO

代码中的 TODO 已按照学生说明文档编号：

| TODO | 对应任务 | 主要位置 |
|---|---|---|
| 0 | 启动并理解模板 | 根目录 README |
| 1 | 修改系统提示词 | `app/agent/prompts.py` |
| 2 | 理解并扩展旅行工具 | `app/agent/tools/` |
| 3 | 完成 Agent Graph 配置 | `app/agent/graph.py` |
| 4 | 完善结构化输出 | `app/schemas/itinerary.py` |
| 5 | 理解和验证 RAG | `app/agent/rag/`、`data/knowledge/` |
| 6 | 完成前端消息状态 | `frontend/src/composables/`、`MessageBubble.vue` |
| 7 | 完善每日行程卡片 | `frontend/src/components/ItineraryDayCard.vue` |
| 8 | 补充测试 | `tests/` |

教师参考实现已经保留。请先阅读 TODO 旁边的任务说明，再逐项修改和测试。
