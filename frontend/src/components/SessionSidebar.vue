<script setup>
defineProps({
  sessions: { type: Array, default: () => [] },
  activeSessionId: { type: Number, default: null },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['create', 'select', 'delete'])
</script>

<template>
  <aside class="sidebar panel-surface" aria-label="旅行会话列表">
    <div class="brand-lockup">
      <div class="brand-mark" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <path d="M4 17.5 11.5 4l1.8 6.7 5.1-2.2-4.1 10.1-3-5.3L4 17.5Z" />
          <path d="m14.3 8.5 2.3-3.2" />
        </svg>
      </div>
      <div>
        <p class="eyebrow">AI TRAVEL STUDIO</p>
        <h1>TripMate</h1>
      </div>
    </div>

    <button class="new-session-button" :disabled="disabled" type="button" @click="emit('create')">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
        <path d="M12 5v14M5 12h14" />
      </svg>
      新建旅行计划
    </button>

    <div class="session-heading">
      <span>你的会话</span>
      <span class="session-count">{{ sessions.length }}</span>
    </div>

    <div class="session-list" role="list">
      <div v-for="session in sessions" :key="session.id" class="session-row" role="listitem">
        <button
          class="session-item"
          :class="{ active: session.id === activeSessionId }"
          :disabled="disabled"
          type="button"
          @click="emit('select', session.id)"
        >
          <span class="session-dot" aria-hidden="true"></span>
          <span class="session-copy">
            <strong>{{ session.title }}</strong>
            <small>{{ session.destination || '尚未确定目的地' }}</small>
          </span>
        </button>
        <button
          class="icon-button session-delete"
          :disabled="disabled"
          type="button"
          aria-label="删除会话"
          title="删除会话"
          @click.stop="emit('delete', session.id)"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
            <path d="M4 7h16M10 11v6M14 11v6M6.5 7l.7 12h9.6l.7-12M9 7l.8-3h4.4l.8 3" />
          </svg>
        </button>
      </div>
    </div>

    <div class="sidebar-footer">
      <div class="status-chip"><span class="status-pulse"></span>本地演示模式</div>
      <p>用一段自然语言，和 Agent 一起把旅程变成计划。</p>
    </div>
  </aside>
</template>
