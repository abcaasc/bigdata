<template>
  <div
    class="metric-card"
    :style="{ '--accent': accent }"
  >
    <!-- 顶部装饰光条 -->
    <div class="card-accent"></div>

    <!-- 头部 -->
    <div class="card-head">
      <div class="head-left">
        <div class="icon-box">
          <slot name="icon">
            <el-icon :size="18" color="var(--text-tertiary)"><DataAnalysis /></el-icon>
          </slot>
        </div>
        <span class="card-title">{{ title }}</span>
      </div>
      <slot name="extra"></slot>
    </div>

    <!-- 数值主体 -->
    <div class="card-body">
      <span class="card-value">{{ displayValue }}</span>
      <span class="card-unit">{{ unit }}</span>
    </div>

    <!-- 底部信息 -->
    <div class="card-foot" v-if="$slots.footer">
      <slot name="footer"></slot>
    </div>

    <!-- 装饰粒子（纯CSS） -->
    <div class="card-particle p1"></div>
    <div class="card-particle p2"></div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, onUnmounted, computed } from 'vue'
import { DataAnalysis } from '@element-plus/icons-vue'

const props = defineProps({
  title: { type: String, default: '指标' },
  value: { type: Number, default: 0 },
  unit: { type: String, default: '' },
  duration: { type: Number, default: 1400 },
  accent: { type: String, default: '#06b6d4' }
})

const displayValue = ref('0')
let frame = null

function animate() {
  const start = performance.now()
  const end = props.value
  const dur = props.duration

  function step(now) {
    const p = Math.min((now - start) / dur, 1)
    const ease = 1 - Math.pow(1 - p, 3)
    displayValue.value = Math.floor(end * ease).toLocaleString('zh-CN')
    if (p < 1) frame = requestAnimationFrame(step)
    else displayValue.value = end.toLocaleString('zh-CN')
  }
  frame = requestAnimationFrame(step)
}

watch(() => props.value, () => animate())
onMounted(() => animate())
onUnmounted(() => { if (frame) cancelAnimationFrame(frame) })
</script>

<style scoped>
.metric-card {
  position: relative;
  background: var(--bg-card);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border: 1px solid var(--border-default);
  border-radius: var(--card-radius);
  padding: 20px 22px 18px;
  overflow: hidden;
  transition: all var(--duration-normal) var(--ease-out);
}

.metric-card:hover {
  border-color: var(--border-hover);
  transform: translateY(-3px);
  box-shadow: var(--shadow-lg);
}

/* ---- 装饰光条 ---- */
.card-accent {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: linear-gradient(90deg, var(--accent), transparent);
  opacity: 0.5;
}

/* ---- 装饰粒子 ---- */
.card-particle {
  position: absolute;
  border-radius: 50%;
  pointer-events: none;
  opacity: 0.08;
}
.card-particle.p1 {
  top: -30px; right: -20px;
  width: 100px; height: 100px;
  background: radial-gradient(circle, var(--accent) 0%, transparent 70%);
}
.card-particle.p2 {
  bottom: -40px; left: -30px;
  width: 120px; height: 120px;
  background: radial-gradient(circle, var(--accent) 0%, transparent 70%);
}

/* ---- 头部 ---- */
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
  position: relative;
  z-index: 1;
}

.head-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.icon-box {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: var(--bg-glass);
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--border-subtle);
}

.card-title {
  font-size: var(--font-size-sm);
  color: var(--text-tertiary);
  font-weight: 500;
}

/* ---- 数值 ---- */
.card-body {
  display: flex;
  align-items: baseline;
  gap: 6px;
  position: relative;
  z-index: 1;
}

.card-value {
  font-size: var(--font-size-2xl);
  font-weight: 800;
  color: var(--text-primary);
  font-family: var(--font-mono);
  letter-spacing: 0.5px;
  line-height: 1.2;
}

.card-unit {
  font-size: var(--font-size-sm);
  color: var(--text-muted);
  font-weight: 500;
}

/* ---- 底部 ---- */
.card-foot {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid var(--border-subtle);
  position: relative;
  z-index: 1;
}
</style>
