<script setup>
// STUDENT TODO 5：尝试增加交通、餐饮或天气字段，并观察组件拆分方式。
defineProps({
  day: { type: Object, required: true },
})
</script>

<template>
  <article class="day-card">
    <div class="day-card-heading">
      <div class="day-number">{{ String(day.day).padStart(2, '0') }}</div>
      <div>
        <p class="eyebrow">DAY {{ day.day }}</p>
        <h4>{{ day.title }}</h4>
      </div>
      <span class="day-cost">约 ¥{{ day.daily_cost }}</span>
    </div>
    <div class="day-timeline">
      <div v-for="item in day.items" :key="`${day.day}-${item.time}-${item.name}`" class="timeline-item">
        <div class="timeline-marker" aria-hidden="true"></div>
        <div class="timeline-copy">
          <div class="timeline-meta"><span>{{ item.time }}</span><span>{{ item.duration }}</span></div>
          <strong>{{ item.name }}</strong>
          <p>{{ item.description }}</p>
        </div>
        <span v-if="item.estimated_cost" class="item-cost">¥{{ item.estimated_cost }}</span>
      </div>
    </div>
  </article>
</template>
