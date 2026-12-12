<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { ChevronLeft, ChevronRight, CircleAlert, Clock, Pencil, Plus, Trash2 } from 'lucide-vue-next'
import type { TimeEntry } from '@/types/portal'
import { timeApi } from '@/services/api'
import { errorMessage } from '@/services/http'
import { usePortalStore } from '@/stores/portal'
import { useSessionStore } from '@/stores/session'
import { useToast } from '@/composables/useToast'
import { formatHours, isoDate } from '@/domain/format'
import PanelCard from '@/components/ui/PanelCard.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import TimeEntryDrawer from '@/components/hours/TimeEntryDrawer.vue'

const store = usePortalStore()
const session = useSessionStore()
const { activeMembers } = storeToRefs(store)
const toast = useToast()

const monthFormat = new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric' })
const dayFormat = new Intl.DateTimeFormat('en-GB', { weekday: 'long', day: 'numeric', month: 'long' })

const month = ref(new Date(new Date().getFullYear(), new Date().getMonth(), 1))
const userId = ref<number>(session.user?.isBreakGlass ? (activeMembers.value[0]?.id ?? 0) : (session.user?.id ?? 0))
const entries = ref<TimeEntry[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')
const loadError = ref('')

const drawerOpen = ref(false)
const editing = ref<TimeEntry | null>(null)

const isLead = computed(() => session.can('lead'))
const monthLabel = computed(() => monthFormat.format(month.value))

async function load(): Promise<void> {
  if (!userId.value) {
    entries.value = []
    state.value = 'ready'
    return
  }
  state.value = 'loading'
  const first = month.value
  const last = new Date(first.getFullYear(), first.getMonth() + 1, 0)
  try {
    entries.value = await timeApi.list({ userId: userId.value, from: isoDate(first), to: isoDate(last) })
    state.value = 'ready'
  } catch (error) {
    loadError.value = errorMessage(error)
    state.value = 'error'
  }
}

watch([month, userId], load, { immediate: true })

function shiftMonth(delta: number): void {
  month.value = new Date(month.value.getFullYear(), month.value.getMonth() + delta, 1)
}

const days = computed(() => {
  const groups = new Map<string, TimeEntry[]>()
  for (const entry of [...entries.value].sort((a, b) => a.startedAt.localeCompare(b.startedAt))) {
    groups.set(entry.day, [...(groups.get(entry.day) ?? []), entry])
  }
  return [...groups.entries()]
    .sort(([a], [b]) => b.localeCompare(a))
    .map(([day, list]) => ({
      day,
      label: dayFormat.format(new Date(`${day}T12:00:00`)),
      entries: list,
      weighted: list.reduce((sum, entry) => sum + entry.hoursWeighted, 0),
    }))
})

const totals = computed(() => ({
  raw: entries.value.reduce((sum, entry) => sum + entry.rawMinutes, 0) / 60,
  weighted: entries.value.reduce((sum, entry) => sum + entry.hoursWeighted, 0),
  cases: new Set(entries.value.map((entry) => entry.caseId)).size,
}))

function openNew(): void {
  editing.value = null
  drawerOpen.value = true
}

function openEdit(entry: TimeEntry): void {
  editing.value = entry
  drawerOpen.value = true
}

async function onSaved(): Promise<void> {
  drawerOpen.value = false
  await Promise.all([load(), store.load()])
}

async function remove(entry: TimeEntry): Promise<void> {
  if (!window.confirm(`Delete ${entry.start}–${entry.end} on ${entry.caseReference}?`)) return
  try {
    await timeApi.remove(entry.id)
    toast.show('Time entry deleted')
    await Promise.all([load(), store.load()])
  } catch (error) {
    toast.show(`Could not delete: ${errorMessage(error)}`, 'error')
  }
}
</script>

<template>
  <div class="hours-page">
    <div class="toolbar">
      <div class="month" role="group" aria-label="Month">
        <button type="button" class="icon-button" aria-label="Previous month" @click="shiftMonth(-1)">
          <ChevronLeft :size="16" aria-hidden="true" />
        </button>
        <span class="month__label">{{ monthLabel }}</span>
        <button type="button" class="icon-button" aria-label="Next month" @click="shiftMonth(1)">
          <ChevronRight :size="16" aria-hidden="true" />
        </button>
      </div>
      <div v-if="isLead" class="field field--inline">
        <label for="hours-member" class="field__label">Analyst</label>
        <select id="hours-member" v-model.number="userId" class="select">
          <option v-for="member in activeMembers" :key="member.id" :value="member.id">{{ member.displayName }}</option>
        </select>
      </div>
      <BaseButton variant="primary" class="toolbar__add" @click="openNew">
        <Plus :size="15" :stroke-width="2.25" aria-hidden="true" />Log hours
      </BaseButton>
    </div>

    <ul class="totals" aria-label="Month totals">
      <li class="total"><span class="total__value mono">{{ formatHours(totals.weighted) }}</span><span class="total__label">weighted</span></li>
      <li class="total"><span class="total__value mono">{{ formatHours(totals.raw) }}</span><span class="total__label">actual</span></li>
      <li class="total"><span class="total__value mono">{{ totals.cases }}</span><span class="total__label">incidents</span></li>
    </ul>

    <PanelCard flush title="Entries" :meta="monthLabel">
      <div v-if="state === 'loading'" class="placeholder" aria-busy="true" aria-label="Loading entries" />
      <EmptyState v-else-if="state === 'error'" :icon="CircleAlert" title="Entries could not be loaded" :description="loadError">
        <BaseButton size="sm" @click="load">Retry</BaseButton>
      </EmptyState>
      <EmptyState
        v-else-if="days.length === 0"
        :icon="Clock"
        title="No hours this month"
        description="Hours logged on an incident appear here and count against its budget."
      >
        <BaseButton @click="openNew">Log hours</BaseButton>
      </EmptyState>
      <div v-else class="table-scroll">
        <table class="data-table entries">
          <caption class="visually-hidden">Time entries for {{ monthLabel }}</caption>
          <thead>
            <tr>
              <th scope="col">Time</th>
              <th scope="col">Incident</th>
              <th scope="col">Comment</th>
              <th scope="col" class="num">Actual</th>
              <th scope="col" class="num">Weighted</th>
              <th scope="col"><span class="visually-hidden">Actions</span></th>
            </tr>
          </thead>
          <tbody v-for="group in days" :key="group.day">
            <tr class="day-row">
              <th scope="rowgroup" colspan="4">{{ group.label }}</th>
              <td class="num mono">{{ formatHours(group.weighted) }}</td>
              <td />
            </tr>
            <tr v-for="entry in group.entries" :key="entry.id">
              <td class="mono">{{ entry.start }}–{{ entry.end }}</td>
              <td>
                <RouterLink :to="{ name: 'incident', params: { id: entry.caseId } }" class="case-link">
                  <span class="mono">{{ entry.caseReference }}</span> {{ entry.caseCodename }}
                </RouterLink>
              </td>
              <td class="comment">{{ entry.comment }}</td>
              <td class="num mono">{{ formatHours(entry.rawMinutes / 60) }}</td>
              <td class="num mono strong">{{ formatHours(entry.hoursWeighted) }}</td>
              <td class="row-actions">
                <button type="button" class="icon-button" :aria-label="`Edit entry ${entry.start}–${entry.end}`" @click="openEdit(entry)">
                  <Pencil :size="14" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  class="icon-button icon-button--danger"
                  :aria-label="`Delete entry ${entry.start}–${entry.end}`"
                  @click="remove(entry)"
                >
                  <Trash2 :size="14" aria-hidden="true" />
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </PanelCard>

    <p class="rules">
      Weighting: ×1 from 08:00 to 18:00 · ×1.2 from 18:00 to 21:00 · ×1.5 from 21:00 to 08:00 · ×2 on Sundays and
      public holidays. The highest rate applies; rates do not add up. Saturday follows the time-of-day rates.
    </p>

    <TimeEntryDrawer :open="drawerOpen" :entry="editing" @close="drawerOpen = false" @saved="onSaved" />
  </div>
</template>

<style scoped>
.hours-page {
  display: flex;
  flex-direction: column;
  gap: 18px;
  animation: fade-in 250ms var(--ease-out);
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px;
}

.toolbar__add {
  margin-left: auto;
}

.month {
  display: flex;
  align-items: center;
  gap: 6px;
}

.month__label {
  min-width: 140px;
  text-align: center;
  font-weight: 600;
}

.field--inline {
  flex-direction: row;
  align-items: center;
  gap: 8px;
}

.field--inline .select {
  width: auto;
  min-width: 180px;
}

.totals {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.total {
  flex: 1 1 160px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 14px 16px;
  background: var(--c-surface);
  border: 1px solid var(--c-line);
  border-radius: var(--radius-card);
}

.total__value {
  font-size: 22px;
  font-weight: 600;
  letter-spacing: -0.02em;
}

.total__label {
  font-size: 12px;
  color: var(--c-ink-subtle);
}

.placeholder {
  height: 160px;
  margin: 16px;
  border-radius: 8px;
  background: var(--c-blue-50);
}

.entries {
  min-width: 640px;
}

.day-row th,
.day-row td {
  background: var(--c-surface-sunken);
  font-size: 12px;
  font-weight: 600;
  color: var(--c-ink-muted);
}

.num {
  text-align: right;
}

.strong {
  font-weight: 600;
}

.comment {
  color: var(--c-ink-muted);
  max-width: 320px;
}

.case-link {
  color: var(--c-ink);
  font-weight: 500;
  text-decoration: none;
}

.case-link:hover {
  color: var(--c-blue);
  text-decoration: underline;
}

.row-actions {
  white-space: nowrap;
  text-align: right;
}

.rules {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--c-ink-subtle);
}
</style>
