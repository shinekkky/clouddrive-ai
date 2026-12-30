<script setup lang="ts">
import { computed } from 'vue'
import type { FunnelResponse } from '@/types/api'

const props = defineProps<{ funnel: FunnelResponse | null }>()

const max = computed(() => {
  if (!props.funnel?.stages.length) return 1
  return Math.max(...props.funnel.stages.map((s) => s.count), 1)
})
</script>

<template>
  <p v-if="!funnel?.stages.length" class="muted small">暂无数据</p>
  <div v-else>
    <div v-for="s in funnel.stages" :key="s.stage" class="funnel-row">
      <span class="funnel-label">{{ s.stage }}</span>
      <div class="funnel-track">
        <div class="funnel-bar" :style="{ width: `${(s.count / max) * 100}%` }" />
      </div>
      <span class="funnel-count">
        {{ s.count }} ({{ s.conversion_rate === null ? '—' : `${(s.conversion_rate * 100).toFixed(0)}%` }})
      </span>
    </div>
  </div>
</template>

<style scoped>
.funnel-row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-2) 0;
}
.funnel-label {
  width: 72px;
  font-size: var(--font-size-sm);
  color: var(--color-text-secondary);
  flex-shrink: 0;
}
.funnel-track {
  flex: 1;
  height: 12px;
  background: var(--color-surface-2);
  border-radius: var(--radius-pill);
  overflow: hidden;
}
.funnel-bar {
  height: 100%;
  background: var(--color-primary);
  border-radius: var(--radius-pill);
  min-width: 2px;
}
.funnel-count {
  font-size: var(--font-size-xs);
  color: var(--color-text-secondary);
  white-space: nowrap;
}
</style>
