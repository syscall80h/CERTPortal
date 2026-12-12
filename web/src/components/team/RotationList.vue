<script setup lang="ts">
import type { RotationSlot } from '@/types/portal'

defineProps<{ slots: RotationSlot[] }>()
</script>

<template>
  <dl v-if="slots.length" class="rotation">
    <div v-for="slot in slots" :key="slot.key" class="slot">
      <dt class="slot__label">{{ slot.label }}</dt>
      <dd class="slot__members">{{ slot.members.length ? slot.members.join(', ') : 'Nobody planned' }}</dd>
    </div>
  </dl>
  <p v-else class="rotation__empty">Plan on-call, coordination and triage in the planning to see this week's rotation.</p>
  <RouterLink to="/planning" class="rotation__link">Open the planning</RouterLink>
</template>

<style scoped>
.rotation {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin: 0;
}

.slot {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  font-size: 13px;
}

.slot__label {
  color: var(--c-ink-subtle);
}

.slot__members {
  margin: 0;
  font-weight: 600;
  text-align: right;
}

.rotation__link {
  display: inline-block;
  margin-top: 14px;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--c-blue);
}

.rotation__empty {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--c-ink-subtle);
}
</style>
