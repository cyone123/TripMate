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

重点事件标签：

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
