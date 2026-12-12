<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { usePortalStore } from '@/stores/portal'
import { INCIDENT_STATUSES, STATUS_LABELS, type StatusFilter } from '@/domain/incident'

withDefaults(defineProps<{ showCounts?: boolean; size?: 'sm' | 'md' }>(), { showCounts: false, size: 'sm' })

const store = usePortalStore()
const { statusFilter, statusCounts } = storeToRefs(store)

const options: { value: StatusFilter; label: string }[] = [
  { value: 'all', label: 'All' },
  ...INCIDENT_STATUSES.map((status) => ({ value: status, label: STATUS_LABELS[status] })),
]
</script>

<template>
  <div class="chips" role="group" aria-label="Filter by status">
    <button
      v-for="option in options"
      :key="option.value"
      type="button"
      class="chip"
      :class="[`chip--${size}`, `chip--${option.value}`, { 'chip--active': statusFilter === option.value }]"
      :aria-pressed="statusFilter === option.value"
      @click="statusFilter = option.value"
    >
      {{ option.label }}
      <span v-if="showCounts" class="chip__count mono">{{ statusCounts[option.value] }}</span>
    </button>
  </div>
</template>

<style scoped>
.chips {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.chip {
  border: 1px solid var(--c-line);
  background: var(--c-surface);
  color: var(--c-ink-muted);
  font-weight: 500;
  border-radius: var(--radius-pill);
  transition:
    background-color 150ms var(--ease-out),
    border-color 150ms var(--ease-out);
}

.chip:hover:not(.chip--active) {
  border-color: var(--c-blue-300);
  color: var(--c-ink);
}

.chip--sm {
  font-size: 12px;
  padding: 4px 10px;
}

.chip--md {
  font-size: 12.5px;
  padding: 6px 12px;
}

.chip__count {
  margin-left: 2px;
  opacity: 0.75;
}

.chip--active {
  border-color: transparent;
  color: var(--fg, #fff);
  background: var(--bg, var(--c-navy));
}

.chip--new { --fg: var(--c-new-fg); --bg: var(--c-new-bg); }
.chip--ongoing { --fg: var(--c-ongoing-fg); --bg: var(--c-ongoing-bg); }
.chip--pending { --fg: var(--c-pending-fg); --bg: var(--c-pending-bg); }
.chip--cleaning { --fg: var(--c-cleaning-fg); --bg: var(--c-cleaning-bg); }
.chip--billing { --fg: var(--c-billing-fg); --bg: var(--c-billing-bg); }
</style>
