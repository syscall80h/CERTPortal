<script setup lang="ts">
import type { WeeklyLoad } from '@/types/portal'

defineProps<{ weeks: WeeklyLoad[] }>()

/** Higher load reads darker; the latest week always uses the brand blue. */
function barColor(ratio: number, isLatest: boolean): string {
  if (isLatest) return 'var(--c-blue)'
  if (ratio >= 0.85) return 'var(--c-blue-500)'
  if (ratio >= 0.7) return 'var(--c-blue-400)'
  if (ratio >= 0.55) return 'var(--c-blue-300)'
  return 'var(--c-blue-200)'
}
</script>

<template>
  <figure class="chart">
    <ol class="bars" role="list">
      <li v-for="(week, index) in weeks" :key="week.week" class="bar">
        <span
          class="bar__fill"
          :style="{ height: `${Math.round(week.ratio * 100)}%`, background: barColor(week.ratio, index === weeks.length - 1) }"
          :title="`${week.week}: ${Math.round(week.ratio * 100)}%`"
        />
        <span class="bar__label mono">{{ week.week }}</span>
        <span class="visually-hidden">{{ Math.round(week.ratio * 100) }}% of contracted hours</span>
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
}
</style>
