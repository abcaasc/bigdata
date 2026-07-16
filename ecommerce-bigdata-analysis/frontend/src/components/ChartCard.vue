<template>
  <div class="chart-card" :style="{ '--accent': accent }">
    <div class="chart-head">
      <div class="chart-title">
        <span class="title-marker"></span>
        <span>{{ title }}</span>
      </div>
      <div class="chart-actions">
        <slot name="actions"></slot>
      </div>
    </div>
    <div class="chart-body">
      <slot></slot>
    </div>
    <!-- 底部装饰 -->
    <div class="chart-glow"></div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, default: '图表' },
  accent: { type: String, default: '#06b6d4' }
})
</script>

<style scoped>
.chart-card {
  position: relative;
  background: var(--bg-card);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border: 1px solid var(--border-default);
  border-radius: var(--card-radius);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  transition: all var(--duration-normal) var(--ease-out);
}

.chart-card:hover {
  border-color: var(--border-hover);
  box-shadow: var(--shadow-lg);
}

.chart-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 22px 10px;
  position: relative;
  z-index: 1;
}

.chart-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: var(--font-size-base);
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: 0.2px;
}

.title-marker {
  width: 3px;
  height: 15px;
  border-radius: 2px;
  background: var(--accent);
  box-shadow: 0 0 6px var(--accent);
}

.chart-actions { display: flex; gap: 8px; align-items: center; }

.chart-body {
  flex: 1;
  min-height: 0;
  padding: 2px 14px 14px;
  position: relative;
  z-index: 1;
}

.chart-body :deep(.chart-container) {
  width: 100%;
  height: 100%;
  min-height: 280px;
}

/* 底部辉光装饰 */
.chart-glow {
  position: absolute;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 60%;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--accent), transparent);
  opacity: 0.15;
}
</style>
