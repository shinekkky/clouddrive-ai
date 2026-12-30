<script setup lang="ts">
import { useRouter } from 'vue-router'

const router = useRouter()
</script>

<template>
  <div class="admin-layout">
    <header class="admin-header">
      <button class="back" @click="router.push('/')">← 返回</button>
      <span class="title">产品分析后台</span>
      <span class="spacer" />
    </header>
    <main class="admin-content">
      <router-view />
    </main>
  </div>
</template>

<style scoped>
.admin-layout {
  min-height: 100dvh;
  background: var(--color-bg);
}
.admin-header {
  position: sticky;
  top: 0;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--header-height);
  padding: 0 var(--space-4);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}
.back {
  border: none;
  background: none;
  color: var(--color-primary);
  font-size: var(--font-size-md);
  cursor: pointer;
}
.title {
  font-weight: 650;
}
.spacer {
  flex: 1;
}
.admin-content {
  padding: var(--space-4);
  max-width: 960px;
  margin: 0 auto;
}
</style>
