<script setup lang="ts">
import { computed, reactive, watch } from 'vue'
import { CircleAlert } from 'lucide-vue-next'
import type { TaskType, TaskTypeInput } from '@/types/portal'
import { taskTypesApi } from '@/services/api'
import { PALETTE, swatch, type PaletteKey } from '@/domain/palette'
import { useSubmit } from '@/composables/useSubmit'
import { useToast } from '@/composables/useToast'
import SideDrawer from '@/components/ui/SideDrawer.vue'
import BaseButton from '@/components/ui/BaseButton.vue'

const props = defineProps<{ open: boolean; taskType?: TaskType | null; nextSortOrder: number }>()
const emit = defineEmits<{ close: []; saved: [taskType: TaskType] }>()

const COLORS = Object.keys(PALETTE) as PaletteKey[]
const toast = useToast()
const { busy, error, run, reset } = useSubmit()
const form = reactive({
  name: '',
  shortLabel: '',
  color: 'navy' as string,
  tentativeColor: '' as string,
  isActive: true,
  sortOrder: 0,
})
const isEdit = computed(() => Boolean(props.taskType))

watch(
  () => props.open,
  (open) => {
    if (!open) return
    reset()
    const current = props.taskType
    Object.assign(form, {
      name: current?.name ?? '',
      shortLabel: current?.shortLabel ?? '',
      color: current?.color ?? 'navy',
      tentativeColor: current?.tentativeColor ?? '',
      isActive: current?.isActive ?? true,
      sortOrder: current?.sortOrder ?? props.nextSortOrder,
    })
  },
  { immediate: true },
)

async function submit(): Promise<void> {
  const body: TaskTypeInput = {
    name: form.name.trim(),
    shortLabel: form.shortLabel.trim().toUpperCase(),
    color: form.color,
    tentativeColor: form.tentativeColor || null,
    isActive: form.isActive,
    sortOrder: Number(form.sortOrder) || 0,
  }
  const saved = await run(() =>
    props.taskType ? taskTypesApi.update(props.taskType.id, body) : taskTypesApi.create(body),
  )
  if (!saved) return
  toast.show(isEdit.value ? `${saved.name} updated` : `${saved.name} added`)
  emit('saved', saved)
}
</script>

<template>
  <SideDrawer :open="open" :title="isEdit ? 'Edit task type' : 'Add a task type'" :busy="busy" @close="emit('close')">
    <form id="task-type-form" class="form" @submit.prevent="submit">
      <div class="form__row">
        <div class="field">
          <label for="type-name" class="field__label">Name</label>
          <input id="type-name" v-model="form.name" class="input" required maxlength="80" data-autofocus />
        </div>
        <div class="field field--short">
          <label for="type-short" class="field__label">Grid label</label>
          <input id="type-short" v-model="form.shortLabel" class="input mono" required maxlength="4" />
        </div>
      </div>

      <fieldset class="swatches">
        <legend class="field__label">Colour</legend>
        <label v-for="color in COLORS" :key="color" class="swatch" :title="PALETTE[color].label">
          <input v-model="form.color" type="radio" name="type-color" :value="color" class="visually-hidden" />
          <span class="swatch__chip mono" :style="{ background: swatch(color).bg, color: swatch(color).fg }">
            {{ form.shortLabel || 'ABC' }}
          </span>
          <span class="visually-hidden">{{ PALETTE[color].label }}</span>
        </label>
      </fieldset>

      <div class="field">
        <label for="type-tentative" class="field__label">Colour while not confirmed</label>
        <select id="type-tentative" v-model="form.tentativeColor" class="select">
          <option value="">Same colour (no confirmation step)</option>
          <option v-for="color in COLORS" :key="color" :value="color">{{ PALETTE[color].label }}</option>
        </select>
        <p class="field__hint">For tasks that a lead confirms later, like an IRP: light blue until confirmed, then dark blue.</p>
      </div>

      <div class="field field--short">
        <label for="type-order" class="field__label">Order in the legend</label>
        <input id="type-order" v-model.number="form.sortOrder" class="input" type="number" min="0" step="1" />
      </div>

      <label class="check">
        <input v-model="form.isActive" type="checkbox" />
        Active (inactive types stay on past days but can no longer be planned)
      </label>
      <p v-if="error" class="form-error" role="alert"><CircleAlert :size="16" aria-hidden="true" />{{ error }}</p>
    </form>
    <template #footer>
      <BaseButton :disabled="busy" @click="emit('close')">Cancel</BaseButton>
      <BaseButton type="submit" form="task-type-form" variant="primary" :disabled="busy">
        {{ busy ? 'Saving…' : isEdit ? 'Save' : 'Add task type' }}
      </BaseButton>
    </template>
  </SideDrawer>
</template>

<style scoped>
.field--short {
  max-width: 140px;
}

.swatches {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0;
  padding: 0;
  border: 0;
}

.swatches legend {
  width: 100%;
  margin-bottom: 6px;
}

.swatch {
  padding: 2px;
  border: 2px solid transparent;
  border-radius: 8px;
  cursor: pointer;
}

.swatch:has(input:checked) {
  border-color: var(--c-ink);
}

.swatch:has(input:focus-visible) {
  outline: 2px solid var(--c-blue);
  outline-offset: 2px;
}

.swatch__chip {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 44px;
  height: 26px;
  padding: 0 6px;
  border-radius: 5px;
  font-size: 11px;
  font-weight: 600;
}
</style>
