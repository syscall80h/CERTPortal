<script setup lang="ts">
import { computed, reactive, watch } from 'vue'
import { CircleAlert } from 'lucide-vue-next'
import type { PlanningCell, PlanningTask, TaskType } from '@/types/portal'
import { swatch } from '@/domain/palette'
import SideDrawer from '@/components/ui/SideDrawer.vue'
import BaseButton from '@/components/ui/BaseButton.vue'

const props = defineProps<{
  open: boolean
  cells: PlanningCell[]
  /** Tasks already in the selected cells. */
  tasks: PlanningTask[]
  taskTypes: TaskType[]
  isLead: boolean
  /** Set when the selection cannot be edited by this user. */
  blockedReason: string
}>()
const emit = defineEmits<{
  close: []
  apply: [choice: { taskTypeId: number; confirmed: boolean; note: string }]
  clear: []
  confirm: []
}>()

const form = reactive({ taskTypeId: 0, confirmed: false, note: '' })

watch(
  () => props.open,
  (open) => {
    if (!open) return
    const first = props.tasks[0]
    const same = first && props.tasks.every((task) => task.taskTypeId === first.taskTypeId)
    form.taskTypeId = same ? first.taskTypeId : (props.taskTypes[0]?.id ?? 0)
    form.confirmed = props.isLead && (props.tasks.length > 0 ? props.tasks.every((task) => task.confirmed) : true)
    form.note = same && props.tasks.every((task) => task.note === first.note) ? first.note : ''
  },
  { immediate: true },
)

const members = computed(() => new Set(props.cells.map((cell) => cell.userId)).size)
const dayCount = computed(() => new Set(props.cells.map((cell) => cell.day)).size)
const tentativeCount = computed(() => props.tasks.filter((task) => !task.confirmed).length)
const summary = computed(
  () =>
    `${props.cells.length} cell${props.cells.length === 1 ? '' : 's'} · ${dayCount.value} day${dayCount.value === 1 ? '' : 's'} · ${members.value} analyst${members.value === 1 ? '' : 's'}`,
)

function submit(): void {
  if (!form.taskTypeId || props.blockedReason) return
  emit('apply', { taskTypeId: form.taskTypeId, confirmed: props.isLead && form.confirmed, note: form.note.trim() })
}
</script>

<template>
  <SideDrawer :open="open" title="Plan the selection" :context="summary" :width="380" @close="emit('close')">
    <form id="planning-form" class="form" @submit.prevent="submit">
      <p v-if="blockedReason" class="form-error" role="alert"><CircleAlert :size="16" aria-hidden="true" />{{ blockedReason }}</p>

      <fieldset class="types">
        <legend class="field__label">Task</legend>
        <label v-for="type in taskTypes" :key="type.id" class="type" :class="{ 'type--checked': form.taskTypeId === type.id }">
          <input v-model="form.taskTypeId" type="radio" name="task-type" :value="type.id" class="visually-hidden" />
          <span class="type__swatch mono" :style="{ background: swatch(type.color).bg, color: swatch(type.color).fg }">
            {{ type.shortLabel }}
          </span>
          <span class="type__name">{{ type.name }}</span>
          <span v-if="type.key === 'incident'" class="type__hint">available for incidents</span>
        </label>
      </fieldset>

      <label v-if="isLead" class="check">
        <input v-model="form.confirmed" type="checkbox" />
        Confirmed
      </label>
      <p v-else class="field__hint">Your days are saved as tentative until a lead confirms them.</p>

      <div class="field">
        <label for="planning-note" class="field__label">Note</label>
        <input id="planning-note" v-model="form.note" class="input" maxlength="200" placeholder="Client, place…" />
      </div>
    </form>

    <template #footer>
      <BaseButton v-if="tasks.length" :disabled="!!blockedReason" @click="emit('clear')">Clear</BaseButton>
      <BaseButton v-if="isLead && tentativeCount" @click="emit('confirm')">Confirm {{ tentativeCount }}</BaseButton>
      <BaseButton type="submit" form="planning-form" variant="primary" :disabled="!!blockedReason || !form.taskTypeId">
        Apply
      </BaseButton>
    </template>
  </SideDrawer>
</template>

<style scoped>
.types {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin: 0;
  padding: 0;
  border: 0;
}

.types legend {
  margin-bottom: 6px;
}

.type {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 7px 9px;
  border: 1px solid transparent;
  border-radius: var(--radius);
  cursor: pointer;
}

.type:hover {
  background: var(--c-blue-50);
}

.type--checked {
  border-color: var(--c-blue);
  background: var(--c-blue-50);
}

.type:has(input:focus-visible) {
  outline: 2px solid var(--c-blue);
  outline-offset: 1px;
}

.type__swatch {
  min-width: 38px;
  padding: 2px 4px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 600;
  text-align: center;
}

.type__name {
  font-size: 13.5px;
  font-weight: 500;
}

.type__hint {
  margin-left: auto;
  font-size: 11.5px;
  color: var(--c-ink-subtle);
}
</style>
