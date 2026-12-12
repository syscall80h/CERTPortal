<script setup lang="ts">
import type { CaseAction } from '@/composables/useCaseActions'
import PanelCard from '@/components/ui/PanelCard.vue'

defineProps<{ actions: CaseAction[] }>()
const emit = defineEmits<{ select: [action: CaseAction] }>()
</script>

<template>
  <PanelCard title="Actions" description="Operations available on this case">
    <ul class="actions">
      <li v-for="action in actions" :key="action.id">
        <button type="button" class="action" @click="emit('select', action)">
          <span class="action__icon" :class="`action__icon--${action.tone}`" aria-hidden="true">
            <component :is="action.icon" :size="14" :stroke-width="2" />
          </span>
          <span class="action__text">
            <span class="action__label">{{ action.label }}</span>
            <span class="action__hint">{{ action.hint }}</span>
          </span>
        </button>
      </li>
    </ul>
  </PanelCard>
</template>

<style scoped>
.actions {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin: -2px -8px -4px;
  padding: 0;
  list-style: none;
}

.action {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  border: 1px solid transparent;
  border-radius: var(--radius);
  background: transparent;
  text-align: left;
  transition:
    background-color 150ms var(--ease-out),
    border-color 150ms var(--ease-out);
}

.action:hover {
  background: var(--c-blue-50);
  border-color: var(--c-line);
}

.action__icon {
  width: 26px;
  height: 26px;
  flex: 0 0 26px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-sm);
  background: var(--c-blue-100);
  color: var(--c-blue);
}

.action__icon--warn {
  background: var(--c-warn-bg);
  color: var(--c-warn-fg);
}

.action__icon--danger {
  background: var(--c-danger-bg);
  color: var(--c-danger-fg);
}

.action__text {
  flex: 1;
  min-width: 0;
}

.action__label {
  display: block;
  font-size: 13px;
  font-weight: 600;
}

.action__hint {
  display: block;
  font-size: 11.5px;
  color: var(--c-ink-subtle);
}
</style>
