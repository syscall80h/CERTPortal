<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { CircleAlert, Pencil, Plus } from 'lucide-vue-next'
import type { TaskType } from '@/types/portal'
import { taskTypesApi } from '@/services/api'
import { errorMessage } from '@/services/http'
import { PALETTE, swatch, type PaletteKey } from '@/domain/palette'
import PanelCard from '@/components/ui/PanelCard.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import LoadingSkeleton from '@/components/ui/LoadingSkeleton.vue'
import SoftTag from '@/components/ui/SoftTag.vue'
import TaskTypeDrawer from './TaskTypeDrawer.vue'

const types = ref<TaskType[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')
const loadError = ref('')
const drawer = ref<{ taskType: TaskType | null } | null>(null)

const nextSortOrder = computed(() => Math.max(0, ...types.value.map((type) => type.sortOrder)) + 1)

async function load(): Promise<void> {
  try {
    types.value = await taskTypesApi.list()
    state.value = 'ready'
  } catch (error) {
    loadError.value = errorMessage(error)
    state.value = 'error'
  }
}

onMounted(load)

function colorLabel(key: string | null): string {
  return key ? (PALETTE[key as PaletteKey]?.label ?? key) : '—'
}

async function onSaved(): Promise<void> {
  drawer.value = null
  await load()
}
</script>

<template>
  <PanelCard title="Planning task types" description="What can be put in a planning cell, with its colour and grid label." flush>
    <template #actions>
      <BaseButton variant="primary" size="sm" @click="drawer = { taskType: null }">
        <Plus :size="14" aria-hidden="true" />Add task type
      </BaseButton>
    </template>

    <LoadingSkeleton v-if="state === 'loading'" :rows="4" />
    <EmptyState v-else-if="state === 'error'" :icon="CircleAlert" title="Task types could not be loaded" :description="loadError">
      <BaseButton @click="load">Retry</BaseButton>
    </EmptyState>
    <div v-else class="table-scroll">
      <table class="data-table types">
        <caption class="visually-hidden">Planning task types</caption>
        <thead>
          <tr>
            <th scope="col" class="types__chip">Grid</th>
            <th scope="col">Name</th>
            <th scope="col">Colour</th>
            <th scope="col">Before confirmation</th>
            <th scope="col" class="types__state">State</th>
            <th scope="col" class="types__actions"><span class="visually-hidden">Actions</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="type in types" :key="type.id" :class="{ 'types__row--inactive': !type.isActive }">
            <td>
              <span class="chip mono" :style="{ background: swatch(type.color).bg, color: swatch(type.color).fg }">
                {{ type.shortLabel }}
              </span>
              <span
                v-if="type.tentativeColor"
                class="chip mono"
                :style="{ background: swatch(type.tentativeColor).bg, color: swatch(type.tentativeColor).fg }"
              >
                {{ type.shortLabel }}?
              </span>
            </td>
            <td class="types__name">{{ type.name }}</td>
            <td>{{ colorLabel(type.color) }}</td>
            <td>{{ type.tentativeColor ? colorLabel(type.tentativeColor) : 'No confirmation step' }}</td>
            <td>
              <SoftTag :tone="type.isActive ? 'success' : 'neutral'">{{ type.isActive ? 'Active' : 'Inactive' }}</SoftTag>
            </td>
            <td class="types__actions">
              <button type="button" class="icon-button" :aria-label="`Edit ${type.name}`" title="Edit" @click="drawer = { taskType: type }">
                <Pencil :size="14" aria-hidden="true" />
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <TaskTypeDrawer
      :open="drawer !== null"
      :task-type="drawer?.taskType"
      :next-sort-order="nextSortOrder"
      @close="drawer = null"
      @saved="onSaved"
    />
  </PanelCard>
</template>

<style scoped>
.types {
  min-width: 720px;
}

.types__chip {
  width: 130px;
}

.types__state {
  width: 110px;
}

.types__actions {
  width: 60px;
  text-align: right;
}

.types__name {
  font-weight: 600;
  color: var(--c-ink);
}

.types__row--inactive .types__name {
  color: var(--c-ink-subtle);
}

.chip {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 40px;
  height: 22px;
  margin-right: 4px;
  padding: 0 6px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 600;
}
</style>
