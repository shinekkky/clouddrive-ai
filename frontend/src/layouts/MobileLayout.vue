<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const moreOpen = ref(false)

const tabs = [
  { name: 'home', label: '首页', icon: '⌂', path: '/' },
  { name: 'search', label: '搜索', icon: '⌕', path: '/search' },
  { name: 'files', label: '文件', icon: '▤', path: '/files' },
  { name: 'assistant', label: 'AI 助手', icon: '✦', path: '/assistant' },
]

const moreLinks = [
  { label: '智能整理', path: '/organization' },
  { label: '智能推荐', path: '/recommendation' },
  { label: '产品分析', path: '/analytics' },
  { label: '功能状态', path: '/status' },
]
</script>

<template>
  <div class="mobile-layout">
    <header class="app-header">
      <span class="brand" @click="router.push('/')">CloudDrive <b>AI</b></span>
      <span class="header-title">{{ route.meta.title }}</span>
      <button class="header-action" @click="router.push('/status')">ⓘ</button>
    </header>

    <main class="app-content">
      <router-view />
    </main>

    <nav class="bottom-nav">
      <button
        v-for="tab in tabs"
        :key="tab.name"
        class="nav-item"
        :class="{ active: route.name === tab.name }"
        @click="router.push(tab.path)"
      >
        <span class="nav-icon">{{ tab.icon }}</span>
        <span class="nav-label">{{ tab.label }}</span>
      </button>
      <div class="nav-item nav-more">
        <button class="nav-more-btn" @click="moreOpen = !moreOpen">
          <span class="nav-icon">⋯</span>
          <span class="nav-label">更多</span>
        </button>
        <div v-if="moreOpen" class="more-menu" @click="moreOpen = false">
          <button v-for="l in moreLinks" :key="l.path" class="more-link" @click="router.push(l.path)">
            {{ l.label }}
          </button>
        </div>
      </div>
    </nav>
  </div>
</template>

<style scoped>
.mobile-layout {
  min-height: 100dvh;
  display: flex;
  flex-direction: column;
  background: var(--color-bg);
}
.app-header {
  position: sticky;
  top: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--header-height);
  padding: 0 var(--space-4);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}
.brand {
  font-weight: 700;
  cursor: pointer;
  color: var(--color-text);
  white-space: nowrap;
}
.brand b {
  color: var(--color-primary);
}
.header-title {
  flex: 1;
  text-align: center;
  font-weight: 600;
  color: var(--color-text-secondary);
}
.header-action {
  border: none;
  background: none;
  font-size: 18px;
  cursor: pointer;
  color: var(--color-text-secondary);
}
.app-content {
  flex: 1;
  padding-bottom: calc(var(--bottom-nav-height) + env(safe-area-inset-bottom) + var(--space-4));
}
.bottom-nav {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 30;
  display: flex;
  background: var(--color-surface);
  border-top: 1px solid var(--color-border);
  height: calc(var(--bottom-nav-height) + env(safe-area-inset-bottom));
  padding-bottom: env(safe-area-inset-bottom);
}
.nav-item {
  flex: 1;
  position: relative;
  border: none;
  background: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  cursor: pointer;
  color: var(--color-text-tertiary);
  font-size: var(--font-size-xs);
}
.nav-item.active {
  color: var(--color-primary);
}
.nav-icon {
  font-size: 20px;
  line-height: 1;
}
.nav-more-btn {
  border: none;
  background: none;
  color: inherit;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  font-size: var(--font-size-xs);
}
.more-menu {
  position: absolute;
  bottom: calc(var(--bottom-nav-height) + var(--space-2));
  right: var(--space-2);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-md);
  padding: var(--space-2);
  display: flex;
  flex-direction: column;
  min-width: 160px;
}
.more-link {
  border: none;
  background: none;
  text-align: left;
  padding: var(--space-3);
  font-size: var(--font-size-md);
  cursor: pointer;
  border-radius: var(--radius-sm);
}
.more-link:active {
  background: var(--color-surface-2);
}
</style>
