<script setup>
import { onMounted } from 'vue'
import ChatPanel from '../components/ChatPanel.vue'
import ItineraryPanel from '../components/ItineraryPanel.vue'
import SessionSidebar from '../components/SessionSidebar.vue'
import { useTravelSession } from '../composables/useTravelSession'

const {
  sessions,
  activeSession,
  activeSessionId,
  messages,
  currentPlan,
  loading,
  activity,
  booting,
  error,
  initialize,
  selectSession,
  createNewSession,
  sendMessage,
  removeSession,
} = useTravelSession()

onMounted(initialize)
</script>

<template>
  <main class="app-shell">
    <div class="ambient-glow glow-one"></div>
    <div class="ambient-glow glow-two"></div>

    <div v-if="booting" class="boot-screen">
      <div class="loader-ring" aria-hidden="true"></div>
      <p>正在打开你的旅行工作台</p>
    </div>

    <div v-else class="workspace-grid">
      <SessionSidebar
        :sessions="sessions"
        :active-session-id="activeSessionId"
        :disabled="loading"
        @create="createNewSession"
        @select="selectSession"
        @delete="removeSession"
      />
      <ChatPanel :messages="messages" :loading="loading" :activity="activity" :error="error" :disabled="!activeSession" @send="sendMessage" />
      <ItineraryPanel :plan="currentPlan" />
    </div>
  </main>
</template>
