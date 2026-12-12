<script setup lang="ts">
export interface Kpi {
  label: string
  value: string
  delta?: string
  deltaTone?: 'warn' | 'info'
  hint: string
}

defineProps<{ kpis: Kpi[] }>()
</script>

<template>
  <ul class="kpis" aria-label="Key figures">
    <li v-for="kpi in kpis" :key="kpi.label" class="kpi">
      <p class="kpi__label">{{ kpi.label }}</p>
      <p class="kpi__figure">
        <span class="kpi__value mono">{{ kpi.value }}</span>
        <span v-if="kpi.delta" class="kpi__delta" :class="`kpi__delta--${kpi.deltaTone ?? 'info'}`">{{ kpi.delta }}</span>
      </p>
      <p class="kpi__hint">{{ kpi.hint }}</p>
    </li>
  </ul>
</template>

<style scoped>
.kpis {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 14px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.kpi {
  padding: 16px 18px;
  background: var(--c-surface);
  border: 1px solid var(--c-line);
  border-radius: var(--radius-card);
}

.kpi p {
  margin: 0;
}

.kpi__label {
  font-size: 11.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: var(--c-ink-subtle);
}

.kpi__figure {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin-top: 10px !important;
}

.kpi__value {
  font-size: 30px;
  font-weight: 600;
  letter-spacing: -0.03em;
  line-height: 1.2;
}

.kpi__delta {
  font-size: 12px;
  font-weight: 600;
}

.kpi__delta--warn {
  color: var(--c-warn-fg);
}

.kpi__delta--info {
  color: var(--c-blue);
}

.kpi__hint {
  margin-top: 6px !important;
  font-size: 12px;
  color: var(--c-ink-subtle);
}
</style>
