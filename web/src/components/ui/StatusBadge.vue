<script setup lang="ts">
import type { IncidentStatus } from '@/types/portal'
import { STATUS_LABELS } from '@/domain/incident'

defineProps<{ status: IncidentStatus }>()
</script>

<template>
  <span class="status" :class="`status--${status}`">
    <span class="status__dot" aria-hidden="true" />{{ STATUS_LABELS[status] }}
  </span>
</template>

<style scoped>
.status {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  padding: 3px 9px;
  border-radius: var(--radius-pill);
  color: var(--fg);
  background: var(--bg);
  white-space: nowrap;
}

.status__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}

.status--new { --fg: var(--c-new-fg); --bg: var(--c-new-bg); }
.status--ongoing { --fg: var(--c-ongoing-fg); --bg: var(--c-ongoing-bg); }
.status--pending { --fg: var(--c-pending-fg); --bg: var(--c-pending-bg); }
.status--cleaning { --fg: var(--c-cleaning-fg); --bg: var(--c-cleaning-bg); }
.status--billing { --fg: var(--c-billing-fg); --bg: var(--c-billing-bg); }
</style>
