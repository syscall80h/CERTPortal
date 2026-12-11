<script setup lang="ts">
export type SoftTagTone = 'success' | 'info' | 'neutral' | 'warn'

defineProps<{ tone: SoftTagTone }>()
</script>

<template>
  <span class="tag" :class="`tag--${tone}`"><slot /></span>
</template>

<style scoped>
.tag {
  display: inline-block;
  font-size: 11.5px;
  font-weight: 600;
  padding: 3px 9px;
  border-radius: var(--radius-pill);
  white-space: nowrap;
}

.tag--success { color: var(--c-success-fg); background: var(--c-success-bg); }
.tag--info { color: var(--c-blue); background: var(--c-blue-100); }
.tag--neutral { color: var(--c-billing-fg); background: var(--c-billing-bg); }
.tag--warn { color: var(--c-warn-fg); background: var(--c-warn-bg); }
</style>
