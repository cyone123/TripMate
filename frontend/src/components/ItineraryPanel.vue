<script setup>
import ItineraryDayCard from './ItineraryDayCard.vue'

defineProps({
  plan: { type: Object, default: null },
})
</script>

<template>
  <section class="itinerary-panel panel-surface" aria-label="旅行行程">
    <header class="itinerary-header">
      <div>
        <p class="eyebrow">YOUR ITINERARY</p>
        <h2>{{ plan?.destination || '等待一份旅程' }}</h2>
      </div>
      <div v-if="plan" class="plan-badge">{{ plan.travel_days }} 天 · ¥{{ plan.budget_estimate }}</div>
    </header>

    <div v-if="!plan" class="empty-plan">
      <div class="route-line" aria-hidden="true"></div>
      <h3>行程会出现在这里</h3>
      <p>当信息足够完整时，Agent 会把对话整理成每日路线。</p>
    </div>

    <div v-else class="plan-scroll">
      <div class="plan-summary">
        <span class="summary-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="M4 17.5 11.5 4l1.8 6.7 5.1-2.2-4.1 10.1-3-5.3L4 17.5Z" />
          </svg>
        </span>
        <p>{{ plan.summary }}</p>
      </div>
      <ItineraryDayCard v-for="day in plan.days" :key="day.day" :day="day" />
      <div v-if="plan.tips?.length" class="tips-card">
        <div class="tips-heading">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
            <path d="M9 18h6M10 21h4M8.5 14.5A6 6 0 1 1 15.5 14c-.9.6-1.5 1.3-1.5 2H10c0-.7-.6-1.4-1.5-2Z" />
          </svg>
          出行提示
        </div>
        <ul>
          <li v-for="tip in plan.tips" :key="tip">{{ tip }}</li>
        </ul>
      </div>
    </div>
  </section>
</template>
