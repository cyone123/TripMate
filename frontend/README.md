# TripMate 前端

## 启动

```powershell
cd frontend
npm install
npm run dev
```

默认请求 `http://localhost:8000/api`，可以通过 `.env` 中的 `VITE_API_BASE_URL` 修改。

## 学生 TODO

适合课堂练习的前端任务位于：

- `src/composables/useTravelSession.js`：发送消息和状态更新；
- `src/components/MessageBubble.vue`：响应类型展示；
- `src/components/ItineraryDayCard.vue`：行程字段绑定。
