<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { search, searchFeedback, STRATEGIES, FILE_TYPE_OPTIONS } from '@/services/search'
import { recentFiles } from '@/services/files'
import type { FileOut, SearchHit, SearchResponse, SearchStrategy, QueryType } from '@/types/api'
import FileTypeIcon from '@/components/FileTypeIcon.vue'
import { useToastStore } from '@/stores/toast'

const toast = useToastStore()

const query = ref('')
const queryType = ref<QueryType>('keyword')
const strategy = ref<SearchStrategy>('hybrid')
const fileType = ref('')
const searching = ref(false)
const result = ref<SearchResponse | null>(null)
const searched = ref(false)
const noResultSuggestions = ref<FileOut[]>([])

async function runSearch() {
  if (!query.value.trim()) return
  searching.value = true
  searched.value = false
  try {
    result.value = await search({
      query: query.value.trim(),
      query_type: queryType.value,
      strategy: strategy.value,
      filters: fileType.value
        ? { file_types: [fileType.value as never] }
        : null,
    })
    searched.value = true
    if (result.value.total === 0) {
      loadSuggestions()
    }
  } catch (e) {
    toast.error(e instanceof Error ? e.message : '搜索失败')
  } finally {
    searching.value = false
  }
}

async function loadSuggestions() {
  try {
    noResultSuggestions.value = (await recentFiles('uploaded', 5)).items
  } catch {
    noResultSuggestions.value = []
  }
}

async function feedback(hit: SearchHit, rating: number) {
  if (!result.value) return
  try {
    await searchFeedback({ search_log_id: result.value.search_log_id ?? undefined, file_id: hit.file.id, rating })
    toast.success('已记录反馈')
  } catch {
    toast.error('反馈提交失败')
  }
}

function clearFilters() {
  fileType.value = ''
  runSearch()
}

onMounted(() => {})
</script>

<template>
  <div class="page">
    <div class="search-box">
      <input
        v-model="query"
        class="input search-input"
        placeholder="搜索文件名或内容，支持自然语言…"
        @keyup.enter="runSearch"
      />
      <button class="btn btn-primary" :disabled="searching" @click="runSearch">
        {{ searching ? '搜索中…' : '搜索' }}
      </button>
    </div>

    <div class="segmented">
      <button class="seg" :class="{ active: queryType === 'keyword' }" @click="queryType = 'keyword'">关键词</button>
      <button class="seg" :class="{ active: queryType === 'natural_language' }" @click="queryType = 'natural_language'">自然语言</button>
    </div>

    <div class="chips">
      <button
        v-for="s in STRATEGIES"
        :key="s.value"
        class="chip"
        :class="{ active: strategy === s.value }"
        :title="s.hint"
        @click="strategy = s.value"
      >
        {{ s.label }}
      </button>
    </div>

    <select v-model="fileType" class="input type-select" @change="() => {}">
      <option v-for="o in FILE_TYPE_OPTIONS" :key="o.value" :value="o.value">{{ o.label }}</option>
    </select>

    <div v-if="searched && result" class="mt-4">
      <div class="result-head">
        <span class="muted small">
          {{ result.latency_ms }}ms · {{ result.total }} 条结果
          <span v-if="result.timings?.bm25_ms != null">· BM25 {{ result.timings.bm25_ms }}ms</span>
          <span v-if="result.timings?.vector_ms != null">· 向量 {{ result.timings.vector_ms }}ms</span>
          <span v-if="result.timings?.rerank_ms != null">· 重排 {{ result.timings.rerank_ms }}ms</span>
        </span>
      </div>

      <p v-if="result.note" class="note">{{ result.note }}</p>

      <div v-if="result.hits.length" class="results">
        <div v-for="hit in result.hits" :key="hit.file.id" class="result-item card">
          <div class="result-top">
            <FileTypeIcon :type="hit.file.file_type" :size="16" />
            <div class="result-names">
              <span class="result-name">{{ hit.file.name }}</span>
              <span v-if="hit.file.title && hit.file.title !== hit.file.name" class="result-title muted small">{{ hit.file.title }}</span>
            </div>
            <span v-if="hit.rerank_score != null" class="rerank-badge">重排 {{ hit.rerank_score.toFixed(3) }}</span>
          </div>
          <p v-if="hit.snippet" class="snippet">{{ hit.snippet }}</p>
          <div class="result-meta small muted">
            <span>{{ hit.relevance_explanation }}</span>
            <span v-if="hit.source_label">📍 {{ hit.source_label }}</span>
            <span>score {{ hit.score.toFixed(3) }}</span>
          </div>
          <div class="result-feedback">
            <button class="fb" title="相关" @click="feedback(hit, 1)">👍 相关</button>
            <button class="fb" title="不相关" @click="feedback(hit, -1)">👎 不相关</button>
          </div>
        </div>
      </div>

      <div v-else class="card empty-result">
        <p>没有找到匹配的文件。</p>
        <p class="muted small">可以尝试：更换关键词、使用自然语言描述、或放宽类型筛选。</p>
        <button v-if="fileType" class="btn btn-secondary mt-2" @click="clearFilters">清除类型筛选</button>
        <div v-if="noResultSuggestions.length" class="mt-4">
          <div class="small muted mb-2">你可能在找最近上传的文件：</div>
          <div v-for="f in noResultSuggestions" :key="f.id" class="sug-row">
            <FileTypeIcon :type="f.file_type" :size="14" />
            <span class="sug-name">{{ f.name }}</span>
          </div>
        </div>
      </div>
    </div>

    <div v-else-if="!searching" class="hint muted small">
      试试「巧克力蛋糕怎么做」「语义检索」「pdf 机器学习」。
    </div>
  </div>
</template>

<style scoped>
.search-box {
  display: flex;
  gap: var(--space-2);
}
.search-input {
  flex: 1;
}
.segmented {
  display: flex;
  background: var(--color-surface-2);
  border-radius: var(--radius-md);
  padding: 3px;
  margin: var(--space-3) 0;
}
.seg {
  flex: 1;
  border: none;
  background: none;
  padding: var(--space-2);
  border-radius: var(--radius-sm);
  cursor: pointer;
  color: var(--color-text-secondary);
  font-size: var(--font-size-sm);
}
.seg.active {
  background: var(--color-surface);
  color: var(--color-primary);
  font-weight: 600;
  box-shadow: var(--shadow-sm);
}
.chips {
  display: flex;
  gap: var(--space-2);
  overflow-x: auto;
  padding-bottom: var(--space-2);
}
.chip {
  flex-shrink: 0;
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  border-radius: var(--radius-pill);
  padding: var(--space-2) var(--space-3);
  font-size: var(--font-size-sm);
  cursor: pointer;
  color: var(--color-text-secondary);
}
.chip.active {
  background: var(--color-primary-weak);
  border-color: var(--color-primary);
  color: var(--color-primary);
  font-weight: 600;
}
.type-select {
  margin-bottom: var(--space-2);
}
.result-head {
  margin-bottom: var(--space-2);
}
.note {
  font-size: var(--font-size-sm);
  color: var(--color-warning);
  margin: var(--space-2) 0;
}
.results {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}
.result-top {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}
.result-names {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.result-name {
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.result-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.rerank-badge {
  font-size: var(--font-size-xs);
  color: var(--color-primary);
  background: var(--color-primary-weak);
  border-radius: var(--radius-pill);
  padding: 2px var(--space-2);
  white-space: nowrap;
}
.snippet {
  font-size: var(--font-size-sm);
  color: var(--color-text-secondary);
  margin: var(--space-2) 0;
  line-height: 1.5;
}
.result-meta {
  display: flex;
  justify-content: space-between;
  gap: var(--space-2);
  flex-wrap: wrap;
}
.result-feedback {
  display: flex;
  gap: var(--space-2);
  margin-top: var(--space-2);
}
.fb {
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  border-radius: var(--radius-sm);
  padding: var(--space-1) var(--space-2);
  cursor: pointer;
  font-size: var(--font-size-sm);
}
.empty-result {
  color: var(--color-text-secondary);
}
.sug-row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-2) 0;
  border-top: 1px solid var(--color-border);
}
.sug-name {
  font-size: var(--font-size-sm);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.hint {
  text-align: center;
  padding: var(--space-8) 0;
}
</style>
