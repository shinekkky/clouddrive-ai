<script setup lang="ts">
import { computed } from 'vue'
import type { FeatureStatus } from '@/types/api'

const props = defineProps<{ status: FeatureStatus }>()

const label = computed(() => {
  switch (props.status) {
    case 'implemented':
      return '已实现'
    case 'interface_established':
      return '接口已建立'
    case 'not_implemented':
      return '待实现'
  }
})
</script>

<template>
  <span class="badge" :class="`badge-${status === 'implemented' ? 'implemented' : status === 'interface_established' ? 'interface' : 'not'}`">
    {{ label }}
  </span>
</template>
