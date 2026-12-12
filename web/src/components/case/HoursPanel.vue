<script setup lang="ts">
import { computed } from 'vue'
import type { Incident } from '@/types/portal'
import { hoursPercent, hoursTone } from '@/domain/incident'
import { formatHours } from '@/domain/format'
import PanelCard from '@/components/ui/PanelCard.vue'

const props = defineProps<{ incident: Incident }>()

const RADIUS = 50
const CIRCUMFERENCE = 2 * Math.PI * RADIUS

const percent = computed(() => hoursPercent(props.incident))
const tone = computed(() => hoursTone(percent.value))
const dash = computed(() => `${((CIRCUMFERENCE * Math.min(percent.value, 100)) / 100).toFixed(1)} ${CIRCUMFERENCE.toFixed(1)}`)
const left = computed(() => Math.round((props.incident.hoursBudget - props.incident.hoursWeighted) * 100) / 100)
</script>

<template>
  <PanelCard title="Hours" description="Weighted hours vs budget">
    <div class="hours">
      <svg viewBox="0 0 128 128" class="ring" aria-hidden="true">
        <circle cx="64" cy="64" :r="RADIUS" class="ring__track" />
        <circle cx="64" cy="64" :r="RADIUS" class="ring__value" :class="`ring__value--${tone}`" :stroke-dasharray="dash" />
      </svg>
      <div class="figures">
        <div v-if="incident.hoursBudget > 0">
          <p class="figures__percent mono">{{ percent }}%</p>
          <p class="figures__caption">of budget consumed</p>
        </div>
        <div v-else>
          <p class="figures__percent mono">—</p>
          <p class="figures__caption">no budget set</p>
        </div>
        <p class="figures__line"><span class="mono strong">{{ formatHours(incident.hoursWeighted) }}</span> weighted</p>
        <p class="figures__line"><span class="mono strong">{{ formatHours(incident.hoursRaw) }}</span> actual</p>
        <p v-if="incident.hoursBudget > 0" class="figures__line">
          <span class="mono strong">{{ formatHours(left) }}</span> left / {{ formatHours(incident.hoursBudget) }}
        </p>
      </div>
    </div>
  </PanelCard>
</template>

<style scoped>
.hours {
  display: flex;
  align-items: center;
  gap: 16px;
}

.ring {
  width: 110px;
  height: 110px;
  flex: 0 0 110px;
  transform: rotate(-90deg);
}

.ring circle {
  fill: none;
  stroke-width: 16;
}

.ring__track {
  stroke: var(--c-blue-100);
}

.ring__value {
  stroke-linecap: round;
  transition: stroke-dasharray 350ms var(--ease-out);
}

.ring__value--ok { stroke: var(--c-blue); }
.ring__value--warn { stroke: var(--c-warn); }
.ring__value--over { stroke: var(--c-danger); }

.figures {
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.figures p {
  margin: 0;
}

.figures__percent {
  font-size: 22px;
  font-weight: 600;
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.figures__caption,
.figures__line {
  font-size: 11.5px;
  color: var(--c-ink-subtle);
}

.figures__line {
  font-size: 12.5px;
}

.strong {
  font-weight: 600;
  color: var(--c-ink);
}
</style>
