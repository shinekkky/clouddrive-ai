<script setup lang="ts">
import { useToastStore } from '@/stores/toast'

const toast = useToastStore()
</script>

<template>
  <router-view />
  <div class="toast-container" aria-live="polite">
    <div v-for="t in toast.toasts" :key="t.id" class="toast" :class="`toast-${t.type}`">
      {{ t.message }}
    </div>
  </div>
</template>

<style scoped>
.toast-container {
  position: fixed;
  left: 50%;
  bottom: calc(var(--bottom-nav-height) + var(--space-4));
  transform: translateX(-50%);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  z-index: 1000;
  width: calc(100% - var(--space-8));
  max-width: 420px;
}
.toast {
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-md);
  font-size: var(--font-size-sm);
  box-shadow: var(--shadow-md);
  text-align: center;
}
.toast-success {
  background: var(--color-success);
  color: #fff;
}
.toast-error {
  background: var(--color-danger);
  color: #fff;
}
.toast-info {
  background: var(--color-text);
  color: #fff;
}
</style>
