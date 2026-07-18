<script setup>
// STUDENT TODO 4：可以根据 response_type 增加“追问”和“行程已更新”等视觉标记。
defineProps({
  message: { type: Object, required: true },
})
</script>

<template>
  <article class="message-row" :class="message.role === 'user' ? 'from-user' : 'from-assistant'">
    <div v-if="message.role !== 'user'" class="avatar agent-avatar" aria-hidden="true">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
        <circle cx="12" cy="12" r="7.5" />
        <path d="M8.5 12h7M12 8.5v7M5 5l2 2M19 5l-2 2" />
      </svg>
    </div>
    <div class="message-content">
      <div v-if="message.role !== 'user'" class="message-label">
        TripMate <span v-if="message.response_type === 'question'" class="label-accent">正在了解你的偏好</span>
      </div>
      <div class="message-bubble" :class="message.role === 'user' ? 'user-bubble' : 'assistant-bubble'">
        {{ message.content }}
      </div>
    </div>
    <div v-if="message.role === 'user'" class="avatar user-avatar" aria-hidden="true">你</div>
  </article>
</template>
