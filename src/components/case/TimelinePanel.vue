<script setup lang="ts">
import { computed } from 'vue'
import type { CaseTimeline } from '@/types/portal'
import PanelCard from '@/components/ui/PanelCard.vue'

const props = defineProps<{ timeline: CaseTimeline; daysOpen: number }>()
const emit = defineEmits<{ export: [] }>()

const WIDTH = 420
const BASELINE = 118
const TOP = 14
const INSET = 6

const peak = computed(() => Math.max(1, ...props.timeline.hours, ...props.timeline.forecast))

function x(index: number): number {
  const steps = Math.max(1, props.timeline.hours.length - 1)
  return INSET + (index * (WIDTH - 2 * INSET)) / steps
}

function y(value: number): number {
  return BASELINE - (value / peak.value) * (BASELINE - TOP)
}

function points(series: number[]): string {
  return series.map((value, index) => `${x(index).toFixed(1)},${y(value).toFixed(1)}`).join(' ')
}

const summary = computed(() => {
  const hours = props.timeline.hours
  return `Cumulative hours rise to ${hours[hours.length - 1] ?? 0}h over ${props.daysOpen} days, against a contract forecast of ${props.timeline.forecast.at(-1) ?? 0}h.`
})
</script>

<template>
  <PanelCard :title="'Timeline'" :meta="`d1 → d+${daysOpen}`">
    <template #actions>
      <button type="button" class="link-button" @click="emit('export')">Export</button>
    </template>
    <figure class="chart">
      <svg :viewBox="`0 0 ${WIDTH} 150`" preserveAspectRatio="none" class="chart__svg" role="img" :aria-label="summary">
        <line x1="0" :y1="BASELINE" :x2="WIDTH" :y2="BASELINE" class="grid grid--base" />
        <line x1="0" y1="80" :x2="WIDTH" y2="80" class="grid" />
        <line x1="0" y1="42" :x2="WIDTH" y2="42" class="grid" />
        <polyline :points="points(timeline.forecast)" class="series series--forecast" />
        <polyline :points="points(timeline.hours)" class="series series--hours" />
        <line
          v-for="marker in timeline.markers"
          :key="marker.label"
          :x1="x(marker.index)"
          y1="8"
          :x2="x(marker.index)"
          :y2="BASELINE"
          class="marker"
          :class="`marker--${marker.tone}`"
        />
      </svg>
      <div class="axis mono" aria-hidden="true">
        <span>d1</span>
        <span v-for="marker in timeline.markers" :key="marker.label" :class="`axis--${marker.tone}`">{{ marker.label }}</span>
        <span>d+{{ daysOpen }}</span>
      </div>
      <figcaption class="legend">
        <span class="legend__item"><span class="legend__swatch legend__swatch--hours" />Cumulative hours</span>
        <span class="legend__item"><span class="legend__swatch legend__swatch--forecast" />Contract forecast</span>
      </figcaption>
    </figure>
  </PanelCard>
</template>

<style scoped>
.link-button {
  border: none;
  background: none;
  padding: 0;
  font-size: 12px;
  font-weight: 600;
  color: var(--c-blue);
}

.link-button:hover {
  color: var(--c-blue-hover);
  text-decoration: underline;
}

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
