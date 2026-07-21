<script setup>
import { nextTick, ref, watch } from 'vue'
import MessageBubble from './MessageBubble.vue'
import MessageComposer from './MessageComposer.vue'

const props = defineProps({
  messages: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  activity: { type: String, default: '' },
  error: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['send'])
const scrollContainer = ref(null)
const collapsed = ref(false)

async function scrollToBottom() {
  await nextTick()
  if (scrollContainer.value) scrollContainer.value.scrollTop = scrollContainer.value.scrollHeight
}

watch(() => props.messages.length, scrollToBottom)
watch(() => props.loading, scrollToBottom)
</script>

<template>
  <section class="chat-panel panel-surface" :class="{ 'is-collapsed': collapsed }" aria-label="旅行规划对话">
    <header class="workspace-header">
      <div>
        <p class="eyebrow">CONVERSATION</p>
        <h2>和你的旅行规划师聊聊</h2>
      </div>
      <div class="header-actions">
        <div class="header-context">
          <span class="context-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <path d="M12 21s6-5.2 6-11a6 6 0 0 0-12 0c0 5.8 6 11 6 11Z" />
              <circle cx="12" cy="10" r="2" />
            </svg>
          </span>
          <span>一步步完善路线</span>
        </div>
        <button
          class="collapse-button"
          type="button"
          :aria-expanded="!collapsed"
          aria-controls="chat-panel-content"
          @click="collapsed = !collapsed"
        >
          <span class="sr-only">{{ collapsed ? '展开对话' : '收起对话' }}</span>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <path :d="collapsed ? 'm7 14 5-5 5 5' : 'm7 10 5 5 5-5'" />
          </svg>
        </button>
      </div>
    </header>

    <div id="chat-panel-content" class="chat-panel-content">
      <div ref="scrollContainer" class="message-scroll" aria-live="polite">
        <div v-if="!messages.length" class="empty-chat">
          <div class="empty-orbit" aria-hidden="true">
            <svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="1.5">
              <circle cx="24" cy="24" r="15" />
              <path d="M9 24h30M24 9c4 4 6 9 6 15s-2 11-6 15c-4-4-6-9-6-15s2-11 6-15Z" />
            </svg>
          </div>
          <h3>从一个想法开始</h3>
          <p>告诉我目的地、天数和预算，我会先帮你补齐关键信息。</p>
          <div class="prompt-suggestions">
            <button type="button" @click="emit('send', '我想带父母去杭州玩 3 天，预算 4000 元，喜欢人文景点')">带父母去杭州 3 天</button>
            <button type="button" @click="emit('send', '我想和朋友去成都玩 2 天，预算 2500 元，喜欢美食')">和朋友去成都吃美食</button>
          </div>
        </div>

        <template v-else>
          <MessageBubble v-for="message in messages" :key="message.id" :message="message" />
        </template>

        <div v-if="loading" class="typing-row" role="status" aria-live="polite">
          <div class="avatar agent-avatar" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
              <circle cx="12" cy="12" r="7.5" />
              <path d="M8.5 12h7M12 8.5v7M5 5l2 2M19 5l-2 2" />
            </svg>
          </div>
          <div class="typing-bubble"><span></span><span></span><span></span><em>{{ activity || '正在整理你的旅程' }}</em></div>
        </div>
      </div>

      <div v-if="error" class="error-banner" role="alert">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
          <circle cx="12" cy="12" r="8.5" /><path d="M12 8v5M12 16h.01" />
        </svg>
        {{ error }}
      </div>
      <MessageComposer :disabled="disabled || loading" @send="emit('send', $event)" />
    </div>
  </section>
</template>
