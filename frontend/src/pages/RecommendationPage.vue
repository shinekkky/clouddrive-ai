<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { getRecommendations, recommendationFeedback } from '@/services/recommendation'
import type { RecommendationItem } from '@/types/api'
import FileTypeIcon from '@/components/FileTypeIcon.vue'
import StateViews from '@/components/StateViews.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { useToastStore } from '@/stores/toast'

const toast = useToastStore()

const loading = ref(true)
const error = ref<string | null>(null)
const items = ref<RecommendationItem[]>([])
const status = ref<'implemented' | 'interface_established' | 'not_implemented'>('implemented')
const note = ref<string | null>(null)

async function load() {
  loading.value = true
  error.value = null
  try {
    const res = await getRecommendations()
    items.value = res.items
    status.value = res.status
    note.value = res.note
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  } finally {
    loading.value = false
  }
}

async function feedback(item: RecommendationItem, type: 'clicked' | 'relevant' | 'not_relevant' | 'hidden') {
  try {
    await recommendationFeedback(item.id, type)
    if (type === 'hidden' || type === 'not_relevant') {
      items.value = items.value.filter((i) => i.id !== item.id)
    }
    toast.success('已记录')
  } catch (e) {
    toast.error(e instanceof Error ? e.message : '操作失败')
  }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="card head">
      <div class="head-row">
        <span class="section-title">智能推荐</span>
        <StatusBadge :status="status" />
      </div>
      <p v-if="note" class="muted small">{{ note }}</p>
    </div>

    <StateViews :loading="loading" :error="error" :empty="items.length === 0" :on-retry="load" empty-title="暂无推荐" empty-hint="使用文件后，这里会推荐最近使用的文件。">
      <div class="rec-list">
        <div v-for="item in items" :key="item.id" class="rec card">
          <div class="rec-top">
            <FileTypeIcon :type="item.file.file_type" :size="16" />
            <span class="rec-name">{{ item.file.name }}</span>
          </div>
          <div class="rec-reason muted small">{{ item.reason }}</div>
          <div class="rec-actions">
            <button class="btn btn-secondary" @click="feedback(item, 'clicked')">打开</button>
            <button class="btn btn-secondary" @click="feedback(item, 'relevant')">👍 相关</button>
            <button class="btn btn-secondary" @click="feedback(item, 'not_relevant')">👎 不相关</button>
            <button class="btn btn-ghost" @click="feedback(item, 'hidden')">隐藏</button>
          </div>
        </div>
      </div>
    </StateViews>
  </div>
</template>

<style scoped>
.head-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.section-title {
  font-weight: 600;
}
.rec-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  margin-top: var(--space-3);
}
.rec-top {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}
.rec-name {
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.rec-reason {
  margin: var(--space-2) 0;
}
.rec-actions {
  display: flex;
  gap: var(--space-2);
  flex-wrap: wrap;
}
.rec-actions .btn {
  padding: var(--space-2) var(--space-3);
  font-size: var(--font-size-sm);
}
</style>
