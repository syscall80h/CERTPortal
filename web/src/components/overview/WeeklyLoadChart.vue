<script setup lang="ts">
import { computed } from 'vue'
import { formatHours } from '@/domain/format'

const props = defineProps<{ weeks: { label: string; hours: number }[] }>()

const peak = computed(() => Math.max(1, ...props.weeks.map((week) => week.hours)))

/** Busier weeks read darker; the current week always uses the brand blue. */
function barColor(ratio: number, isLatest: boolean): string {
  if (isLatest) return 'var(--c-blue)'
  if (ratio >= 0.85) return 'var(--c-blue-500)'
  if (ratio >= 0.6) return 'var(--c-blue-400)'
  if (ratio >= 0.35) return 'var(--c-blue-300)'
  return 'var(--c-blue-200)'
}
</script>

<template>
  <figure class="chart">
    <ol class="bars" role="list">
      <li v-for="(week, index) in weeks" :key="week.label" class="bar">
        <span
          class="bar__fill"
          :style="{
            height: `${Math.max(2, Math.round((week.hours / peak) * 100))}%`,
            background: barColor(week.hours / peak, index === weeks.length - 1),
          }"
          :title="`Week of ${week.label}: ${formatHours(week.hours)}`"
        />
        <span class="bar__label mono">{{ week.label }}</span>
        <span class="visually-hidden">Week of {{ week.label }}: {{ formatHours(week.hours) }} weighted</span>
      </li>
    </ol>
  </figure>
</template>

<style scoped>
.chart {
  margin: 4px 0 0;
}

.bars {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  height: 120px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.bar {
  flex: 1;
  min-width: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  align-items: center;
  gap: 6px;
}

.bar__fill {
  width: 100%;
  max-height: calc(100% - 20px);
  border-radius: 4px 4px 2px 2px;
}

.bar__label {
  font-size: 10px;
  color: var(--c-ink-subtle);
  white-space: nowrap;
}

@media (max-width: 480px) {
  .bars {
    gap: 3px;
  }

  .bar__label {
    font-size: 9px;
    letter-spacing: -0.03em;
  }
}
</style>
