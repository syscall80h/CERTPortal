<script setup lang="ts">
import { computed } from 'vue'
import type { CaseDetail } from '@/types/portal'
import { formatHours } from '@/domain/format'
import PanelCard from '@/components/ui/PanelCard.vue'

const props = defineProps<{ incident: CaseDetail }>()

const WIDTH = 420
const BASELINE = 118
const TOP = 14
const INSET = 6
const DAY_MS = 86_400_000

function dayIndex(iso: string): number {
  return Math.round((Date.parse(`${iso}T00:00:00Z`) - Date.parse(`${props.incident.openedOn}T00:00:00Z`)) / DAY_MS)
}

/** Cumulative weighted hours, one point per day since the case opened. */
const cumulative = computed(() => {
  const days = Math.max(1, props.incident.daysOpen, ...props.incident.dailyHours.map((entry) => dayIndex(entry.day)))
  const perDay = new Array<number>(days + 1).fill(0)
  for (const entry of props.incident.dailyHours) {
    const index = dayIndex(entry.day)
    if (index >= 0 && index < perDay.length) perDay[index]! += entry.hoursWeighted
  }
  let total = 0
  return perDay.map((hours) => (total += hours))
})

const peak = computed(() => Math.max(1, props.incident.hoursBudget, ...cumulative.value))

function x(index: number): number {
  const steps = Math.max(1, cumulative.value.length - 1)
  return INSET + (index * (WIDTH - 2 * INSET)) / steps
}

function y(value: number): number {
  return BASELINE - (value / peak.value) * (BASELINE - TOP)
}

const hoursLine = computed(() => cumulative.value.map((value, index) => `${x(index).toFixed(1)},${y(value).toFixed(1)}`).join(' '))
const lastDay = computed(() => cumulative.value.length - 1)

const summary = computed(
  () =>
    `Cumulative weighted hours reach ${formatHours(cumulative.value.at(-1) ?? 0)} over ${lastDay.value} days` +
    (props.incident.hoursBudget > 0 ? `, against a budget of ${formatHours(props.incident.hoursBudget)}.` : '.'),
)
</script>

<template>
  <PanelCard title="Timeline" :meta="`d1 → d+${lastDay}`">
    <figure class="chart">
      <svg :viewBox="`0 0 ${WIDTH} 150`" preserveAspectRatio="none" class="chart__svg" role="img" :aria-label="summary">
        <line x1="0" :y1="BASELINE" :x2="WIDTH" :y2="BASELINE" class="grid grid--base" />
        <line x1="0" y1="80" :x2="WIDTH" y2="80" class="grid" />
        <line x1="0" y1="42" :x2="WIDTH" y2="42" class="grid" />
        <line
          v-if="incident.hoursBudget > 0"
          :x1="INSET"
          :y1="y(incident.hoursBudget)"
          :x2="WIDTH - INSET"
          :y2="y(incident.hoursBudget)"
          class="series series--forecast"
        />
        <polyline :points="hoursLine" class="series series--hours" />
      </svg>
      <div class="axis mono" aria-hidden="true">
        <span>d1</span>
        <span>d+{{ lastDay }}</span>
      </div>
      <figcaption class="legend">
        <span class="legend__item"><span class="legend__swatch legend__swatch--hours" />Cumulative weighted hours</span>
        <span v-if="incident.hoursBudget > 0" class="legend__item">
          <span class="legend__swatch legend__swatch--forecast" />Budget
        </span>
      </figcaption>
    </figure>
  </PanelCard>
</template>

<style scoped>


.chart {
  margin: 0;
}

.chart__svg {
  width: 100%;
  height: 150px;
  overflow: visible;
}

.grid {
  stroke: var(--c-line-soft);
  stroke-width: 1;
  vector-effect: non-scaling-stroke;
}

.grid--base {
  stroke: var(--c-line);
}

.series {
  fill: none;
  stroke-linejoin: round;
  stroke-linecap: round;
  vector-effect: non-scaling-stroke;
}

.series--hours {
  stroke: var(--c-blue);
  stroke-width: 2.5;
}

.series--forecast {
  stroke: oklch(0.72 0.07 62);
  stroke-width: 2;
  stroke-dasharray: 4 4;
}

.marker {
  stroke-width: 1;
  stroke-dasharray: 3 3;
  vector-effect: non-scaling-stroke;
}

.marker--warn { stroke: oklch(0.78 0.1 62); }
.marker--pending { stroke: oklch(0.78 0.1 300); }

.axis {
  display: flex;
  justify-content: space-between;
  margin-top: 2px;
  font-size: 10.5px;
  color: var(--c-ink-subtle);
}

.axis--warn { color: var(--c-warn-fg); }
.axis--pending { color: var(--c-pending-fg); }

.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-top: 12px;
  font-size: 11.5px;
  color: var(--c-ink-muted);
}

.legend__item {
  display: flex;
  align-items: center;
  gap: 6px;
}

.legend__swatch {
  width: 14px;
  height: 2px;
}

.legend__swatch--hours { background: var(--c-blue); }
.legend__swatch--forecast { background: oklch(0.72 0.07 62); }
</style>
