<script setup lang="ts">
import { computed } from 'vue'
import type { FileType } from '@/types/api'

const props = defineProps<{ type: FileType; size?: number }>()

const ICONS: Record<FileType, string> = {
  document: '📄',
  spreadsheet: '📊',
  presentation: '📑',
  image: '🖼️',
  pdf: '📕',
  video: '🎬',
  audio: '🎵',
  archive: '🗜️',
  other: '📎',
}

const color = computed(() => `var(--file-${props.type})`)
</script>

<template>
  <span class="file-icon" :style="{ '--icon-color': color, fontSize: `${size ?? 20}px` }">
    {{ ICONS[type] }}
  </span>
</template>

<style scoped>
.file-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.2em;
  height: 2.2em;
  background: color-mix(in srgb, var(--icon-color) 12%, transparent);
  border-radius: var(--radius-sm);
  line-height: 1;
}
</style>
