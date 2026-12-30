<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { get } from '@/services/http'
import type { FeatureStatusOut } from '@/types/api'
import StatusBadge from '@/components/StatusBadge.vue'
import StateViews from '@/components/StateViews.vue'

const loading = ref(true)
const error = ref<string | null>(null)
const features = ref<FeatureStatusOut[]>([])

async function load() {
  loading.value = true
  error.value = null
  try {
    features.value = await get<FeatureStatusOut[]>('/status')
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <h1 class="page-title">功能实现状态</h1>
    <StateViews :loading="loading" :error="error" :on-retry="load">
      <div class="card">
        <div v-for="f in features" :key="f.feature" class="status-row">
          <div class="status-main">
            <span class="status-feature">{{ f.feature }}</span>
            <span v-if="f.note" class="muted small">{{ f.note }}</span>
          </div>
          <StatusBadge :status="f.status" />
        </div>
      </div>
    </StateViews>
  </div>
</template>

<style scoped>
.status-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-3) 0;
  border-bottom: 1px solid var(--color-border);
}
.status-row:last-child {
  border-bottom: none;
}
.status-main {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.status-feature {
  font-weight: 550;
  font-size: var(--font-size-sm);
}
</style>
