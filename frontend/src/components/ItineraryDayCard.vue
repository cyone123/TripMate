<script setup>
// STUDENT TODO 7：完善每日行程卡片
//
// 任务目标：把 TravelPlan.days 中的数据转换成清晰、可读、可扩展的 Vue 组件。
//
// 基础要求：
// 1. 正确展示 day、title、time、name、description、duration 和 estimated_cost；
// 2. 处理字段为空、items 为空或新增字段不存在的情况；
// 3. 可以增加天气、交通、餐饮或预约提示；
// 4. 保证桌面端和手机端都能阅读，不因为字段变长产生横向溢出。
//
// 验收方式：修改一个 TravelPlan 字段后，确认后端、API 和此组件能够完整联动。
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
