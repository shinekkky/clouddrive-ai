<script setup lang="ts">
import { computed } from 'vue'
import FileTypeIcon from './FileTypeIcon.vue'
import type { FileOut } from '@/types/api'

const props = defineProps<{ file: FileOut }>()

const emit = defineEmits<{ (e: 'click', file: FileOut): void }>()

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`
  return `${(bytes / 1024 / 1024 / 1024).toFixed(2)} GB`
}

const sizeLabel = computed(() => formatSize(props.file.size_bytes))
</script>

<template>
  <button class="file-item" @click="emit('click', file)">
    <FileTypeIcon :type="file.file_type" />
    <div class="file-meta">
      <div class="file-name">{{ file.name }}</div>
      <div class="file-sub muted small">
        {{ sizeLabel }}
        <span v-if="file.is_favorite" class="fav">★</span>
        <span v-if="file.index_status === 'indexed'" class="indexed">已索引</span>
      </div>
    </div>
    <span class="chevron muted">›</span>
  </button>
</template>

<style scoped>
.file-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  width: 100%;
  padding: var(--space-3);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  cursor: pointer;
  text-align: left;
}
.file-item:active {
  background: var(--color-surface-2);
}
.file-meta {
  flex: 1;
  min-width: 0;
}
.file-name {
  font-size: var(--font-size-md);
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.file-sub {
  display: flex;
  gap: var(--space-2);
  align-items: center;
}
.fav {
  color: var(--color-warning);
}
.indexed {
  color: var(--color-success);
}
.chevron {
  font-size: var(--font-size-xl);
}
</style>
