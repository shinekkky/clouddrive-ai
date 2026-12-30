<script setup lang="ts">
import { onMounted, ref } from 'vue'
import {
  classify,
  executeSuggestion,
  listAiSuggestions,
  listClassifications,
  listSimilarity,
  listTags,
  rejectSuggestion,
  setClassificationStatus,
  undoOperation,
} from '@/services/organization'
import type { Classification, SimilarityGroup, Suggestion, TagOut } from '@/types/api'
import StatusBadge from '@/components/StatusBadge.vue'
import { useToastStore } from '@/stores/toast'

const toast = useToastStore()

const tab = ref<'classify' | 'tags' | 'similarity' | 'suggestions'>('classify')
const loading = ref(true)
const error = ref<string | null>(null)
const classifications = ref<Classification[]>([])
const tags = ref<TagOut[]>([])
const groups = ref<SimilarityGroup[]>([])
const suggestions = ref<Suggestion[]>([])

async function load() {
  loading.value = true
  error.value = null
  try {
    const [c, t, g, s] = await Promise.all([
      listClassifications(),
      listTags(),
      listSimilarity(),
      listAiSuggestions(),
    ])
    classifications.value = c.items
    tags.value = t
    groups.value = g
    suggestions.value = s
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  } finally {
    loading.value = false
  }
}

async function onClassifyAll() {
  try {
    const r = await classify()
    classifications.value = [...r.items, ...classifications.value]
    toast.success(`已分类 ${r.items.length} 个文件`)
  } catch (e) {
    toast.error(e instanceof Error ? e.message : '分类失败')
  }
}

async function onSetStatus(c: Classification, status: 'accepted' | 'rejected') {
  await setClassificationStatus(c.id, status)
  c.status = status
  toast.success(status === 'accepted' ? '已接受' : '已拒绝')
}

async function onExecute(s: Suggestion) {
  await executeSuggestion(s.id)
  s.status = 'executed'
  toast.success('已执行（可撤销）')
}

async function onReject(s: Suggestion) {
  await rejectSuggestion(s.id)
  s.status = 'rejected'
  toast.success('已拒绝')
}

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="tabs">
      <button class="tab" :class="{ active: tab === 'classify' }" @click="tab = 'classify'">分类</button>
      <button class="tab" :class="{ active: tab === 'tags' }" @click="tab = 'tags'">标签</button>
      <button class="tab" :class="{ active: tab === 'similarity' }" @click="tab = 'similarity'">重复·相似·版本</button>
      <button class="tab" :class="{ active: tab === 'suggestions' }" @click="tab = 'suggestions'">整理建议</button>
    </div>

    <div v-if="loading" class="muted small mt-4">加载中…</div>
    <div v-else-if="error" class="card mt-4">{{ error }}</div>

    <template v-else>
      <!-- Classifications -->
      <div v-if="tab === 'classify'">
        <button class="btn btn-primary btn-block mt-4" @click="onClassifyAll">AI 分类全部未分类文件</button>
        <div v-if="!classifications.length" class="muted small mt-4">暂无分类，点击上方按钮开始。</div>
        <div v-for="c in classifications" :key="c.id" class="card item mt-2">
          <div class="item-head">
            <span class="item-title">{{ c.category }}<span v-if="c.subcategory"> / {{ c.subcategory }}</span></span>
            <span class="badge" :class="c.source === 'ai' ? 'badge-implemented' : 'badge-not'">{{ c.source === 'ai' ? 'AI' : '规则' }}</span>
          </div>
          <div class="muted small">{{ c.reason }}</div>
          <div class="item-actions">
            <button class="btn btn-secondary" @click="onSetStatus(c, 'accepted')">接受</button>
            <button class="btn btn-ghost" @click="onSetStatus(c, 'rejected')">拒绝</button>
          </div>
        </div>
      </div>

      <!-- Tags -->
      <div v-else-if="tab === 'tags'">
        <div v-if="!tags.length" class="muted small mt-4">暂无标签。可在文件详情或 AI 助手中生成。</div>
        <div class="tag-cloud mt-4">
          <span v-for="t in tags" :key="t.id" class="tag">{{ t.name }}<span class="tag-type">{{ t.tag_type }}</span></span>
        </div>
      </div>

      <!-- Similarity -->
      <div v-else-if="tab === 'similarity'">
        <div v-if="!groups.length" class="muted small mt-4">暂未发现重复 / 相似 / 版本关系。</div>
        <div v-for="g in groups" :key="g.id" class="card item mt-2">
          <div class="item-head">
            <span class="item-title">{{ { duplicate: '精确重复', similar: '内容相似', version: '疑似版本' }[g.group_type] }}</span>
            <span class="muted small">{{ g.group_type === 'version' && g.confidence < 0.8 ? '待确认' : '' }}</span>
          </div>
          <div class="muted small">{{ g.reason }} · {{ g.file_ids.length }} 个文件</div>
        </div>
      </div>

      <!-- Suggestions -->
      <div v-else>
        <div v-if="!suggestions.length" class="muted small mt-4">暂无整理建议。</div>
        <div v-for="s in suggestions" :key="s.id" class="card item mt-2">
          <div class="item-head">
            <span class="item-title">{{ s.suggested_action }}</span>
            <StatusBadge :status="s.status === 'executed' ? 'implemented' : s.status === 'pending' ? 'interface_established' : 'not_implemented'" />
          </div>
          <div class="muted small">{{ s.reason }}</div>
          <div v-if="s.status === 'pending'" class="item-actions">
            <button class="btn btn-primary" @click="onExecute(s)">执行</button>
            <button class="btn btn-ghost" @click="onReject(s)">拒绝</button>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.tabs {
  display: flex;
  gap: var(--space-1);
  overflow-x: auto;
}
.tab {
  flex-shrink: 0;
  border: none;
  background: none;
  padding: var(--space-2) var(--space-3);
  cursor: pointer;
  color: var(--color-text-secondary);
  border-bottom: 2px solid transparent;
  font-size: var(--font-size-sm);
}
.tab.active {
  color: var(--color-primary);
  border-bottom-color: var(--color-primary);
  font-weight: 600;
}
.item {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}
.item-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.item-title {
  font-weight: 600;
}
.item-actions {
  display: flex;
  gap: var(--space-2);
}
.item-actions .btn {
  padding: var(--space-2) var(--space-3);
  font-size: var(--font-size-sm);
}
.tag-cloud {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}
.tag {
  background: var(--color-primary-weak);
  color: var(--color-primary);
  border-radius: var(--radius-pill);
  padding: var(--space-1) var(--space-3);
  font-size: var(--font-size-sm);
  display: inline-flex;
  gap: var(--space-1);
  align-items: baseline;
}
.tag-type {
  font-size: var(--font-size-xs);
  color: var(--color-text-tertiary);
}
</style>
