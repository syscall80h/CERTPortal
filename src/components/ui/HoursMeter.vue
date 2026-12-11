<script setup lang="ts">
import { computed } from 'vue'
import { hoursTone } from '@/domain/incident'

const props = defineProps<{ used: number; budget: number }>()

const percent = computed(() => Math.round((props.used / props.budget) * 100))
const tone = computed(() => hoursTone(percent.value))
</script>

<template>
  <div class="hours">
    <div class="hours__value mono">{{ used }}/{{ budget }}h</div>
    <div
      class="hours__track"
      role="meter"
      :aria-valuenow="percent"
      aria-valuemin="0"
      aria-valuemax="100"
      :aria-label="`${percent}% of budget used`"
    >
      <div class="hours__fill" :class="`hours__fill--${tone}`" :style="{ width: `${Math.min(percent, 100)}%` }" />
    </div>
  </div>
</template>

<style scoped>
.hours__value {
  font-size: 12.5px;
  font-weight: 500;
}

.hours__track {
  height: 5px;
  margin-top: 6px;
  border-radius: 4px;
  background: var(--c-line-soft);
  overflow: hidden;
}

.hours__fill {
  height: 100%;
  border-radius: 4px;
  transition: width 350ms var(--ease-out);
}

.hours__fill--ok { background: var(--c-blue); }
.hours__fill--warn { background: var(--c-warn); }
.hours__fill--over { background: var(--c-danger); }
</style>
