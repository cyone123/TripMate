<script setup>
import { computed } from 'vue'

import { renderMarkdown } from '../utils/markdown.js'

const props = defineProps({
  message: { type: Object, required: true },
})

const renderedContent = computed(() => renderMarkdown(props.message.content))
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
        <span v-else-if="message.response_type === 'itinerary'">行程已生成</span>
      </div>
      <div class="message-bubble" :class="message.role === 'user' ? 'user-bubble' : 'assistant-bubble'">
        <div class="markdown-body" v-html="renderedContent"></div>
      </div>
    </div>
    <div v-if="message.role === 'user'" class="avatar user-avatar" aria-hidden="true">你</div>
  </article>
</template>
