<script setup lang="ts">
defineProps<{
  loading?: boolean
  empty?: boolean
  error?: string | null
  emptyTitle?: string
  emptyHint?: string
  onRetry?: () => void
}>()
</script>

<template>
  <div v-if="loading" class="state">
    <div class="spinner" aria-label="加载中" />
    <p class="muted small">加载中…</p>
  </div>
  <div v-else-if="error" class="state">
    <div class="state-emoji">⚠️</div>
    <p class="state-title">出错了</p>
    <p class="muted small">{{ error }}</p>
    <button v-if="onRetry" class="btn btn-secondary mt-2" @click="onRetry">重试</button>
  </div>
  <div v-else-if="empty" class="state">
    <div class="state-emoji">📭</div>
    <p class="state-title">{{ emptyTitle || '暂无内容' }}</p>
    <p class="muted small">{{ emptyHint || '这里还没有数据。' }}</p>
  </div>
  <slot v-else />
</template>

<style scoped>
.state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: var(--space-8) var(--space-4);
  text-align: center;
  gap: var(--space-1);
}
.state-emoji {
  font-size: 40px;
}
.state-title {
  font-weight: 600;
  margin: var(--space-2) 0 0;
}
.spinner {
  width: 28px;
  height: 28px;
  border: 3px solid var(--color-border);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
