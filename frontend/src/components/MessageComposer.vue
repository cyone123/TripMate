<script setup>
import { ref } from 'vue'

defineProps({
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['send'])
const content = ref('')

function submit() {
  if (!content.value.trim()) return
  emit('send', content.value)
  content.value = ''
}

function handleKeydown(event) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    submit()
  }
}
</script>

<template>
  <form class="composer" @submit.prevent="submit">
    <label class="sr-only" for="travel-message">输入你的旅行需求</label>
    <textarea
      id="travel-message"
      v-model="content"
      :disabled="disabled"
      rows="1"
      placeholder="继续告诉我你的想法，例如：第二天想安排得轻松一点……"
      @keydown="handleKeydown"
    ></textarea>
    <button class="send-button" type="submit" :disabled="disabled || !content.trim()" aria-label="发送消息">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
        <path d="m4 4 16 8-16 8 3-8-3-8Z" /><path d="M7 12h13" />
      </svg>
    </button>
    <span class="composer-hint">Enter 发送 · Shift + Enter 换行</span>
  </form>
</template>
