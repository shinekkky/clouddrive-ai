<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { deleteFile, downloadFile, listFiles, updateFile, uploadFile } from '@/services/files'
import type { FileOut, FileType } from '@/types/api'
import FileListItem from '@/components/FileListItem.vue'
import StateViews from '@/components/StateViews.vue'
import { useToastStore } from '@/stores/toast'

const toast = useToastStore()

const categories: { label: string; value: FileType | 'all' | 'favorite' }[] = [
  { label: '全部', value: 'all' },
  { label: '文档', value: 'document' },
  { label: '图片', value: 'image' },
  { label: '表格', value: 'spreadsheet' },
  { label: '演示文稿', value: 'presentation' },
  { label: '收藏', value: 'favorite' },
]

const activeCategory = ref<FileType | 'all' | 'favorite'>('all')
const query = ref('')
const loading = ref(true)
const error = ref<string | null>(null)
const files = ref<FileOut[]>([])
const total = ref(0)

const selected = ref<FileOut | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)

async function load() {
  loading.value = true
  error.value = null
  try {
    const res = await listFiles({
      file_type: activeCategory.value === 'all' || activeCategory.value === 'favorite' ? undefined : activeCategory.value,
      is_favorite: activeCategory.value === 'favorite' ? true : undefined,
      query: query.value || undefined,
    })
    files.value = res.items
    total.value = res.total
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  } finally {
    loading.value = false
  }
}

function setCategory(c: FileType | 'all' | 'favorite') {
  activeCategory.value = c
  load()
}

function triggerUpload() {
  fileInput.value?.click()
}

async function onFileChange(ev: Event) {
  const input = ev.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  try {
    await uploadFile(file)
    toast.success(`已上传「${file.name}」`)
    await load()
  } catch (e) {
    toast.error(e instanceof Error ? e.message : '上传失败')
  }
}

async function onRename() {
  if (!selected.value) return
  const name = prompt('重命名文件', selected.value.name)
  if (!name || name === selected.value.name) return
  try {
    await updateFile(selected.value.id, { name })
    toast.success('已重命名')
    selected.value = null
    await load()
  } catch (e) {
    toast.error(e instanceof Error ? e.message : '重命名失败')
  }
}

async function onToggleFavorite() {
  if (!selected.value) return
  try {
    await updateFile(selected.value.id, { is_favorite: !selected.value.is_favorite })
    toast.success(selected.value.is_favorite ? '已取消收藏' : '已收藏')
    selected.value = null
    await load()
  } catch (e) {
    toast.error(e instanceof Error ? e.message : '操作失败')
  }
}

async function onDelete() {
  if (!selected.value) return
  if (!confirm(`确定删除「${selected.value.name}」？`)) return
  try {
    await deleteFile(selected.value.id)
    toast.success('已删除')
    selected.value = null
    await load()
  } catch (e) {
    toast.error(e instanceof Error ? e.message : '删除失败')
  }
}

function onDownload() {
  if (!selected.value) return
  downloadFile(selected.value.id, selected.value.name).catch((e) => toast.error(e.message))
  selected.value = null
}

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="toolbar">
      <input v-model="query" class="input" placeholder="按文件名筛选…" @keyup.enter="load" />
      <button class="btn btn-primary" @click="triggerUpload">上传</button>
    </div>
    <input ref="fileInput" type="file" hidden @change="onFileChange" />

    <div class="chips">
      <button
        v-for="c in categories"
        :key="c.value"
        class="chip"
        :class="{ active: activeCategory === c.value }"
        @click="setCategory(c.value)"
      >
        {{ c.label }}
      </button>
    </div>

    <StateViews :loading="loading" :error="error" :empty="files.length === 0" :on-retry="load" empty-title="暂无文件" empty-hint="点击右上角「上传」添加文件。">
      <div class="file-list">
        <FileListItem v-for="f in files" :key="f.id" :file="f" @click="selected = f" />
      </div>
      <p class="muted small mt-2">共 {{ total }} 个文件</p>
    </StateViews>

    <!-- File action sheet -->
    <div v-if="selected" class="overlay" @click.self="selected = null">
      <div class="sheet">
        <div class="sheet-title">{{ selected.name }}</div>
        <button class="sheet-action" @click="onDownload">下载</button>
        <button class="sheet-action" @click="onToggleFavorite">{{ selected.is_favorite ? '取消收藏' : '收藏' }}</button>
        <button class="sheet-action" @click="onRename">重命名</button>
        <button class="sheet-action danger" @click="onDelete">删除</button>
        <button class="sheet-action cancel" @click="selected = null">取消</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.toolbar {
  display: flex;
  gap: var(--space-2);
  margin-bottom: var(--space-3);
}
.toolbar .input {
  flex: 1;
}
.chips {
  display: flex;
  gap: var(--space-2);
  overflow-x: auto;
  margin-bottom: var(--space-3);
  padding-bottom: var(--space-1);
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
.file-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}
.overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.35);
  z-index: 50;
  display: flex;
  align-items: flex-end;
}
.sheet {
  width: 100%;
  background: var(--color-surface);
  border-radius: var(--radius-lg) var(--radius-lg) 0 0;
  padding: var(--space-4);
  display: flex;
  flex-direction: column;
}
.sheet-title {
  font-weight: 600;
  margin-bottom: var(--space-3);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.sheet-action {
  border: none;
  background: none;
  text-align: left;
  padding: var(--space-4) var(--space-2);
  font-size: var(--font-size-md);
  cursor: pointer;
  border-top: 1px solid var(--color-border);
}
.sheet-action.danger {
  color: var(--color-danger);
}
.sheet-action.cancel {
  color: var(--color-text-tertiary);
}
</style>
