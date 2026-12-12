<script setup lang="ts">
import type { Component } from 'vue'

defineProps<{ title: string; description?: string; icon?: Component }>()
</script>

<template>
  <div class="empty">
    <component :is="icon" v-if="icon" class="empty__icon" :size="26" :stroke-width="1.5" aria-hidden="true" />
    <p class="empty__title">{{ title }}</p>
    <p v-if="description" class="empty__description">{{ description }}</p>
    <div v-if="$slots.default" class="empty__actions"><slot /></div>
  </div>
</template>

<style scoped>
.empty {
  padding: 48px 20px;
  text-align: center;
}

.empty__icon {
  color: var(--c-blue-300);
}

.empty__title {
  margin: 10px 0 0;
  font-weight: 600;
}

.empty__description {
  margin: 4px 0 0;
  font-size: 13px;
  color: var(--c-ink-subtle);
}

.empty__actions {
  margin-top: 14px;
}
</style>
