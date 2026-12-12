<script setup lang="ts">
import type { CollectorStatus } from '@/types/portal'
import { formatRelative } from '@/domain/format'
import { useNow } from '@/composables/useNow'

defineProps<{ collector: CollectorStatus }>()
const now = useNow()
</script>

<template>
  <div class="alert" role="alert">
    <span class="alert__dot" aria-hidden="true" />
    <p class="alert__title">Velociraptor server “{{ collector.name }}” is unreachable</p>
    <p class="alert__body">
      <template v-if="collector.lastSeenAt">Last client check-in {{ formatRelative(collector.lastSeenAt, now) }}. </template>
      <template v-if="collector.checkedAt">Checked {{ formatRelative(collector.checkedAt, now) }}</template>
      <template v-if="collector.error"> · {{ collector.error }}</template>
    </p>
  </div>
</template>

<style scoped>
.alert {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 12px;
  padding: 11px 15px;
  border: 1px solid var(--c-danger-line);
  border-radius: 10px;
  background: var(--c-danger-bg);
}

.alert__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--c-danger);
  animation: pulse 2s infinite;
}

.alert__title,
.alert__body {
  margin: 0;
}

.alert__title {
  font-size: 13px;
  font-weight: 600;
  color: var(--c-danger-fg);
}

.alert__body {
  font-size: 12.5px;
  color: var(--c-danger-fg);
}
</style>
