<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getHome, uploadFile } from '@/services/files'
import { getRecommendations } from '@/services/recommendation'
import type { HomeOverview, RecommendationItem } from '@/types/api'
import { formatDate, formatSize } from '@/utils/format'
import FileListItem from '@/components/FileListItem.vue'
import StateViews from '@/components/StateViews.vue'
import { useToastStore } from '@/stores/toast'

const router = useRouter()
const toast = useToastStore()

const loading = ref(true)
const error = ref<string | null>(null)
const home = ref<HomeOverview | null>(null)
const recommendations = ref<RecommendationItem[]>([])
const uploading = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)

async function load() {
  loading.value = true
  error.value = null
  try {
    const [h, rec] = await Promise.all([getHome(), getRecommendations(6)])
    home.value = h
    recommendations.value = rec.items
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  } finally {
    loading.value = false
  }
}

function triggerUpload() {
  fileInput.value?.click()
}

async function onFileChange(ev: Event) {
  const input = ev.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  uploading.value = true
  try {
    await uploadFile(file)
    toast.success(`已上传「${file.name}」`)
    await load()
  } catch (e) {
    toast.error(e instanceof Error ? e.message : '上传失败')
  } finally {
    uploading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <StateViews :loading="loading" :error="error" :on-retry="load">
      <template v-if="home">
        <!-- Storage overview -->
        <section class="card storage-card">
          <div class="storage-head">
            <span class="storage-title">存储空间</span>
            <span class="muted small">{{ formatSize(home.storage.used_bytes) }} / {{ formatSize(home.storage.quota_bytes) }}</span>
          </div>
          <div class="storage-bar">
            <div
              class="storage-fill"
              :style="{ width: `${Math.min(100, (home.storage.used_bytes / home.storage.quota_bytes) * 100)}%` }"
            />
          </div>
          <div class="storage-stats small muted">
            <span>{{ home.storage.file_count }} 个文件</span>
            <span>{{ home.storage.folder_count }} 个文件夹</span>
            <span v-if="home.storage.index_pending_count">待索引 {{ home.storage.index_pending_count }}</span>
          </div>
        </section>

        <!-- Quick upload -->
        <button class="btn btn-primary btn-block mt-4" :disabled="uploading" @click="triggerUpload">
          {{ uploading ? '上传中…' : '＋ 快速上传' }}
        </button>
        <input ref="fileInput" type="file" hidden @change="onFileChange" />

        <!-- AI discovery -->
        <section class="card mt-4">
          <div class="section-title">✨ AI 智能发现</div>
          <p class="muted small" style="margin: 4px 0 0">{{ home.ai_discovery.note }}</p>
        </section>

        <!-- Smart tidy reminder -->
        <section class="card mt-4" @click="router.push('/organization')">
          <div class="section-title">🧹 智能整理提醒</div>
          <p class="muted small" style="margin: 4px 0 0">查看分类与重复文件建议 →</p>
        </section>

        <!-- Recommendations -->
        <section v-if="recommendations.length" class="mt-4">
          <div class="section-title">为你推荐</div>
          <div class="file-list">
            <FileListItem v-for="r in recommendations" :key="r.id" :file="r.file" @click="() => router.push('/files')" />
          </div>
        </section>

        <!-- Recent files -->
        <section class="mt-4">
          <div class="section-title">最近使用</div>
          <div v-if="home.recent_files.length" class="file-list">
            <FileListItem v-for="f in home.recent_files" :key="f.id" :file="f" @click="() => router.push('/files')" />
          </div>
          <p v-else class="muted small">暂无最近使用的文件。</p>
        </section>

        <!-- Recent uploads -->
        <section class="mt-4">
          <div class="section-title">最近上传</div>
          <div v-if="home.recent_uploads.length" class="file-list">
            <FileListItem v-for="f in home.recent_uploads" :key="f.id" :file="f" @click="() => router.push('/files')" />
          </div>
          <p v-else class="muted small">暂无上传记录。</p>
        </section>

        <!-- Recent activity -->
        <section class="mt-4 mb-4">
          <div class="section-title">最近活动</div>
          <div v-if="home.recent_activity.length" class="card">
            <div v-for="a in home.recent_activity" :key="a.id" class="activity-row">
              <span class="activity-dot" />
              <span class="activity-name">{{ a.event_name }}</span>
              <span class="muted small">{{ formatDate(a.occurred_at) }}</span>
            </div>
          </div>
          <p v-else class="muted small">暂无活动记录。</p>
        </section>
      </template>
    </StateViews>
  </div>
</template>

<style scoped>
.storage-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
}
.storage-title {
  font-weight: 600;
}
.storage-bar {
  height: 8px;
  background: var(--color-surface-2);
  border-radius: var(--radius-pill);
  margin: var(--space-3) 0;
  overflow: hidden;
}
.storage-fill {
  height: 100%;
  background: var(--color-primary);
  border-radius: var(--radius-pill);
  transition: width 0.3s ease;
}
.storage-stats {
  display: flex;
  gap: var(--space-4);
}
.section-title {
  font-weight: 600;
  margin-bottom: var(--space-2);
}
.file-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}
.activity-row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-2) 0;
  border-bottom: 1px solid var(--color-border);
}
.activity-row:last-child {
  border-bottom: none;
}
.activity-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--color-primary);
  flex-shrink: 0;
}
.activity-name {
  flex: 1;
  font-size: var(--font-size-sm);
}
</style>
