<script setup lang="ts">
import type { Priority } from '@/types/portal'

defineProps<{ priority: Priority }>()
</script>

<template>
  <span class="priority mono" :class="`priority--${priority.toLowerCase()}`" :title="`Priority ${priority}`">
    {{ priority }}
  </span>
</template>

<style scoped>
.priority {
  display: inline-block;
  font-size: 10.5px;
  font-weight: 700;
  line-height: 1.5;
  padding: 0 6px;
  border-radius: 4px;
}

.priority--p1 { color: var(--c-danger-fg); background: var(--c-danger-bg); }
.priority--p2 { color: var(--c-warn-fg); background: var(--c-warn-bg); }
.priority--p3 { color: var(--c-billing-fg); background: var(--c-billing-bg); }
</style>
