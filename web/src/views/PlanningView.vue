<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { CalendarCheck, ChevronLeft, ChevronRight, CircleAlert, Filter } from 'lucide-vue-next'
import type { Planning, PlanningCell, PlanningTask, TaskType } from '@/types/portal'
import { planningApi, taskTypesApi } from '@/services/api'
import { errorMessage } from '@/services/http'
import { useSessionStore } from '@/stores/session'
import { useToast } from '@/composables/useToast'
import { todayIso } from '@/domain/format'
import { swatch } from '@/domain/palette'
import { cellKey, rectangle, weekdaysOf, type GridPoint } from '@/domain/planning'
import BaseButton from '@/components/ui/BaseButton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import LoadingSkeleton from '@/components/ui/LoadingSkeleton.vue'
import PlanningEditor from '@/components/planning/PlanningEditor.vue'

const session = useSessionStore()
const toast = useToast()

const year = ref(new Date().getFullYear())
const planning = ref<Planning | null>(null)
const taskTypes = ref<TaskType[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')
const loadError = ref('')

const hidden = ref(new Set<number>())
const anchor = ref<GridPoint | null>(null)
const focus = ref<GridPoint>({ row: 0, col: 0 })
const editorOpen = ref(false)
const dragging = ref(false)
const grid = ref<HTMLElement | null>(null)

const today = todayIso()
const isLead = computed(() => session.can('lead'))
const canEdit = computed(() => session.can('analyst'))

async function load(): Promise<void> {
  state.value = 'loading'
  try {
    const [data, types] = await Promise.all([planningApi.get(year.value), taskTypesApi.list()])
    planning.value = data
    taskTypes.value = types
    state.value = 'ready'
  } catch (error) {
    loadError.value = errorMessage(error)
    state.value = 'error'
  }
}

watch(year, async () => {
  anchor.value = null
  focus.value = { row: 0, col: 0 }
  await load()
})

onMounted(async () => {
  await load()
  if (year.value === new Date().getFullYear()) goToToday()
})

const days = computed(() => weekdaysOf(year.value))
const columns = computed(() => (planning.value?.members ?? []).filter((member) => !hidden.value.has(member.id)))
const holidays = computed(() => new Map((planning.value?.holidays ?? []).map((holiday) => [holiday.day, holiday.name])))
const tasks = computed(() => new Map((planning.value?.tasks ?? []).map((task) => [cellKey(task.userId, task.day), task])))
const typesById = computed(() => new Map(taskTypes.value.map((type) => [type.id, type])))
const activeTypes = computed(() => taskTypes.value.filter((type) => type.isActive))

function taskAt(row: number, col: number): PlanningTask | undefined {
  const member = columns.value[col]
  const day = days.value[row]
  return member && day ? tasks.value.get(cellKey(member.id, day.iso)) : undefined
}

function cellStyle(task: PlanningTask | undefined): Record<string, string> {
  if (!task) return {}
  const type = typesById.value.get(task.taskTypeId)
  const colour = swatch(!task.confirmed && type?.tentativeColor ? type.tentativeColor : type?.color)
  return { background: colour.bg, color: colour.fg }
}

function cellLabel(row: number, col: number): string {
  const task = taskAt(row, col)
  const member = columns.value[col]!
  const day = days.value[row]!
  const holiday = holidays.value.get(day.iso)
  if (holiday) return `${member.displayName}, ${day.label}: ${holiday}`
  if (!task) return `${member.displayName}, ${day.label}: free`
  const type = typesById.value.get(task.taskTypeId)
  return `${member.displayName}, ${day.label}: ${type?.name ?? 'Task'}${task.confirmed ? '' : ' (tentative)'}${task.note ? `, ${task.note}` : ''}`
}

// ---- Selection ----------------------------------------------------------------------------

const selection = computed(() => rectangle(anchor.value ?? focus.value, focus.value))

function isSelected(row: number, col: number): boolean {
  const { rows, cols } = selection.value
  return row >= rows[0] && row <= rows[1] && col >= cols[0] && col <= cols[1]
}

/** Plannable cells of the selection: holidays are skipped. */
const selectedCells = computed<PlanningCell[]>(() => {
  const { rows, cols } = selection.value
  const cells: PlanningCell[] = []
  for (let row = rows[0]; row <= rows[1]; row++) {
    const day = days.value[row]
    if (!day || holidays.value.has(day.iso)) continue
    for (let col = cols[0]; col <= cols[1]; col++) {
      const member = columns.value[col]
      if (member) cells.push({ userId: member.id, day: day.iso })
    }
  }
  return cells
})

const selectedTasks = computed(() =>
  selectedCells.value.map((cell) => tasks.value.get(cellKey(cell.userId, cell.day))).filter((task): task is PlanningTask => !!task),
)

/** Analysts may only plan their own column. */
const outsideOwnColumn = computed(
  () => !isLead.value && selectedCells.value.some((cell) => cell.userId !== session.user?.id),
)

function moveTo(point: GridPoint, extend: boolean): void {
  const row = Math.max(0, Math.min(days.value.length - 1, point.row))
  const col = Math.max(0, Math.min(columns.value.length - 1, point.col))
  if (extend) anchor.value = anchor.value ?? { ...focus.value }
  else anchor.value = null
  focus.value = { row, col }
  void nextTick(() => focusCell())
}

function focusCell(): void {
  const cell = grid.value?.querySelector<HTMLElement>(`[data-cell="${focus.value.row}:${focus.value.col}"]`)
  cell?.focus({ preventScroll: false })
}

function onCellPointerDown(event: PointerEvent, row: number, col: number): void {
  if (event.button !== 0) return
  moveTo({ row, col }, event.shiftKey)
  if (!event.shiftKey) anchor.value = { row, col }
  dragging.value = true
}

function onCellPointerEnter(row: number, col: number): void {
  if (dragging.value) focus.value = { row, col }
}

function stopDragging(): void {
  dragging.value = false
}

onMounted(() => window.addEventListener('pointerup', stopDragging))
onBeforeUnmount(() => window.removeEventListener('pointerup', stopDragging))

function onGridKeydown(event: KeyboardEvent): void {
  const moves: Record<string, [number, number]> = {
    ArrowUp: [-1, 0],
    ArrowDown: [1, 0],
    ArrowLeft: [0, -1],
    ArrowRight: [0, 1],
    PageUp: [-5, 0],
    PageDown: [5, 0],
  }
  const move = moves[event.key]
  if (move) {
    event.preventDefault()
    moveTo({ row: focus.value.row + move[0], col: focus.value.col + move[1] }, event.shiftKey)
  } else if (event.key === 'Enter' || event.key === 'F2') {
    event.preventDefault()
    openEditor()
  } else if (event.key === 'Delete' || event.key === 'Backspace') {
    event.preventDefault()
    void clearSelection()
  } else if (event.key === 'Escape') {
    anchor.value = null
  }
}

function goToToday(): void {
  const index = days.value.findIndex((day) => day.iso >= today)
  if (index < 0) return
  anchor.value = null
  focus.value = { row: index, col: Math.min(focus.value.col, Math.max(0, columns.value.length - 1)) }
  void nextTick(() => {
    const container = grid.value
    const cell = container?.querySelector<HTMLElement>(`[data-cell="${index}:${focus.value.col}"]`)
    if (!container || !cell) return
    // Scroll the grid only, not the page.
    container.scrollTop = cell.offsetTop - container.clientHeight / 2
    cell.focus({ preventScroll: true })
  })
}

// ---- Editing ------------------------------------------------------------------------------

function openEditor(): void {
  if (!canEdit.value || selectedCells.value.length === 0) return
  editorOpen.value = true
}

function merge(saved: PlanningTask[], removed: PlanningCell[] = []): void {
  if (!planning.value) return
  const map = new Map(tasks.value)
  for (const cell of removed) map.delete(cellKey(cell.userId, cell.day))
  for (const task of saved) map.set(cellKey(task.userId, task.day), task)
  planning.value = { ...planning.value, tasks: [...map.values()] }
}

async function apply(choice: { taskTypeId: number; confirmed: boolean; note: string }): Promise<void> {
  const cells = selectedCells.value
  try {
    merge(await planningApi.set({ cells, ...choice }))
    editorOpen.value = false
    toast.show(`${cells.length} day${cells.length === 1 ? '' : 's'} planned`)
    void nextTick(focusCell)
  } catch (error) {
    toast.show(errorMessage(error), 'error')
  }
}

async function clearSelection(): Promise<void> {
  if (!canEdit.value) return
  const cells = selectedCells.value.filter((cell) => tasks.value.has(cellKey(cell.userId, cell.day)))
  if (cells.length === 0) return
  try {
    await planningApi.clear(cells)
    merge([], cells)
    editorOpen.value = false
    toast.show(`${cells.length} day${cells.length === 1 ? '' : 's'} cleared`)
    void nextTick(focusCell)
  } catch (error) {
    toast.show(errorMessage(error), 'error')
  }
}

async function confirmSelection(): Promise<void> {
  const cells = selectedTasks.value.filter((task) => !task.confirmed).map(({ userId, day }) => ({ userId, day }))
  if (cells.length === 0) return
  try {
    merge(await planningApi.confirm(cells))
    editorOpen.value = false
    toast.show(`${cells.length} day${cells.length === 1 ? '' : 's'} confirmed`)
  } catch (error) {
    toast.show(errorMessage(error), 'error')
  }
}

function toggleMember(id: number, visible: boolean): void {
  const next = new Set(hidden.value)
  if (visible) next.delete(id)
  else next.add(id)
  hidden.value = next
  focus.value = { row: focus.value.row, col: 0 }
  anchor.value = null
}
</script>

<template>
  <div class="planning-page">
    <div class="toolbar">
      <div class="year" role="group" aria-label="Year">
        <button type="button" class="icon-button" aria-label="Previous year" @click="year--">
          <ChevronLeft :size="16" aria-hidden="true" />
        </button>
        <span class="year__label mono">{{ year }}</span>
        <button type="button" class="icon-button" aria-label="Next year" @click="year++">
          <ChevronRight :size="16" aria-hidden="true" />
        </button>
      </div>
      <BaseButton size="sm" @click="year === new Date().getFullYear() ? goToToday() : (year = new Date().getFullYear())">
        <CalendarCheck :size="14" aria-hidden="true" />Today
      </BaseButton>

      <details v-if="planning && planning.members.length" class="filter">
        <summary class="filter__toggle">
          <Filter :size="14" aria-hidden="true" />Analysts
          <span class="mono">{{ columns.length }}/{{ planning.members.length }}</span>
        </summary>
        <div class="filter__menu">
          <label v-for="member in planning.members" :key="member.id" class="check">
            <input
              type="checkbox"
              :checked="!hidden.has(member.id)"
              @change="toggleMember(member.id, ($event.target as HTMLInputElement).checked)"
            />
            {{ member.displayName }}
          </label>
        </div>
      </details>

      <ul class="legend" aria-label="Task types">
        <li v-for="type in activeTypes" :key="type.id" class="legend__item">
          <span class="legend__swatch mono" :style="{ background: swatch(type.color).bg, color: swatch(type.color).fg }">
            {{ type.shortLabel }}
          </span>
          {{ type.name }}
          <span
            v-if="type.tentativeColor"
            class="legend__swatch legend__swatch--small"
            :style="{ background: swatch(type.tentativeColor).bg }"
            :title="`${type.name}, tentative`"
          />
          <span v-if="type.tentativeColor" class="legend__hint">tentative</span>
        </li>
      </ul>
    </div>

    <LoadingSkeleton v-if="state === 'loading'" :rows="8" />
    <div v-else-if="state === 'error'" class="panel-box" role="alert">
      <EmptyState :icon="CircleAlert" title="The planning could not be loaded" :description="loadError">
        <BaseButton @click="load">Retry</BaseButton>
      </EmptyState>
    </div>
    <div v-else-if="columns.length === 0" class="panel-box">
      <EmptyState
        :icon="CalendarCheck"
        title="No analyst to plan"
        description="Active team members appear as columns. Add members from the Team page, or show hidden analysts."
      />
    </div>

    <div v-else ref="grid" class="grid-scroll" @keydown="onGridKeydown">
      <p id="planning-help" class="visually-hidden">
        Arrow keys move, Shift and arrows select a range, Enter edits, Delete clears.
      </p>
      <table class="planning" role="grid" :aria-label="`Planning ${year}`" aria-describedby="planning-help" :aria-multiselectable="true">
        <thead>
          <tr>
            <th scope="col" class="corner">Date</th>
            <th v-for="member in columns" :key="member.id" scope="col" class="member">
              {{ member.displayName }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="(day, row) in days"
            :key="day.iso"
            :class="{ monday: day.isMonday, today: day.iso === today, holiday: holidays.has(day.iso) }"
          >
            <th scope="row" class="date">
              <span class="date__inner">
                <span class="date__label mono">{{ day.label }}</span>
                <span v-if="day.isMonday || row === 0" class="date__week mono">W{{ day.week }}</span>
              </span>
            </th>
            <td
              v-for="(member, col) in columns"
              :key="member.id"
              role="gridcell"
              class="cell"
              :class="{
                'cell--selected': isSelected(row, col),
                'cell--focus': focus.row === row && focus.col === col,
                'cell--tentative': taskAt(row, col) && !taskAt(row, col)!.confirmed,
              }"
              :style="cellStyle(taskAt(row, col))"
              :data-cell="`${row}:${col}`"
              :tabindex="focus.row === row && focus.col === col ? 0 : -1"
              :aria-selected="isSelected(row, col)"
              :aria-label="cellLabel(row, col)"
              :title="holidays.get(day.iso) ?? taskAt(row, col)?.note ?? undefined"
              @pointerdown="onCellPointerDown($event, row, col)"
              @pointerenter="onCellPointerEnter(row, col)"
              @dblclick="openEditor"
            >
              <span v-if="holidays.has(day.iso)" class="cell__holiday">{{ col === 0 ? holidays.get(day.iso) : '' }}</span>
              <span v-else-if="taskAt(row, col)" class="cell__label mono">
                {{ typesById.get(taskAt(row, col)!.taskTypeId)?.shortLabel }}
                <span v-if="taskAt(row, col)!.note" class="cell__note" aria-hidden="true">•</span>
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <p v-if="state === 'ready' && columns.length" class="hint">
      Click or drag to select days, Shift + arrows to extend, Enter or double-click to plan, Delete to clear.
      <template v-if="!isLead && canEdit">You can plan your own column; a lead confirms it.</template>
    </p>

    <PlanningEditor
      :open="editorOpen"
      :cells="selectedCells"
      :tasks="selectedTasks"
      :task-types="activeTypes"
      :is-lead="isLead"
      :blocked-reason="outsideOwnColumn ? 'You can only plan your own column. Narrow the selection to it.' : ''"
      @close="editorOpen = false"
      @apply="apply"
      @clear="clearSelection"
      @confirm="confirmSelection"
    />
  </div>
</template>

<style scoped>
.planning-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
  animation: fade-in 250ms var(--ease-out);
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
}

.year {
  display: flex;
  align-items: center;
  gap: 4px;
}

.year__label {
  min-width: 52px;
  text-align: center;
  font-weight: 600;
}

.filter {
  position: relative;
}

.filter__toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  border: 1px solid var(--c-line);
  border-radius: var(--radius);
  background: var(--c-surface);
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  list-style: none;
}

.filter__toggle::-webkit-details-marker {
  display: none;
}

.filter__menu {
  position: absolute;
  z-index: 20;
  top: calc(100% + 6px);
  left: 0;
  min-width: 220px;
  max-height: 320px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  border: 1px solid var(--c-line);
  border-radius: var(--radius);
  background: var(--c-surface);
  box-shadow: var(--shadow-pop);
}

.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 14px;
  margin: 0 0 0 auto;
  padding: 0;
  list-style: none;
}

.legend__item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--c-ink-muted);
}

.legend__swatch {
  min-width: 30px;
  padding: 1px 4px;
  border-radius: 4px;
  font-size: 10.5px;
  font-weight: 600;
  text-align: center;
}

.legend__swatch--small {
  min-width: 14px;
  height: 14px;
  padding: 0;
}

.legend__hint {
  font-size: 11px;
  color: var(--c-ink-subtle);
}

.panel-box {
  background: var(--c-surface);
  border: 1px solid var(--c-line);
  border-radius: var(--radius-card);
}

.grid-scroll {
  max-height: calc(100vh - 230px);
  min-height: 320px;
  overflow: auto;
  border: 1px solid var(--c-line);
  border-radius: var(--radius-card);
  background: var(--c-surface);
  user-select: none;
}

.planning {
  border-collapse: separate;
  border-spacing: 0;
  font-size: 12.5px;
}

.planning thead th {
  position: sticky;
  top: 0;
  z-index: 2;
  padding: 10px 8px;
  border-bottom: 1px solid var(--c-line-strong);
  background: var(--c-surface-sunken);
  font-weight: 600;
  text-align: left;
  white-space: nowrap;
}

.planning .corner {
  left: 0;
  z-index: 3;
}

.member {
  min-width: 104px;
}

.date {
  position: sticky;
  left: 0;
  z-index: 1;
  min-width: 128px;
  height: 30px;
  padding: 0 10px;
  border-right: 1px solid var(--c-line-strong);
  border-bottom: 1px solid var(--c-line-soft);
  background: var(--c-surface);
  font-weight: 500;
  text-align: left;
  white-space: nowrap;
}

.date__inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.date__week {
  font-size: 11px;
  font-weight: 600;
  color: var(--c-ink-muted);
}

.monday th,
.monday td {
  border-top: 2px solid var(--c-line-strong);
}

.today .date {
  background: var(--c-blue);
  color: #fff;
}

.today .date__week {
  color: var(--c-blue-200);
}

.holiday .date,
.holiday .cell {
  background: repeating-linear-gradient(135deg, var(--c-surface-sunken) 0 6px, var(--c-line-soft) 6px 12px);
  color: var(--c-ink-subtle);
}

.cell {
  height: 30px;
  padding: 0 8px;
  border-right: 1px solid var(--c-line-soft);
  border-bottom: 1px solid var(--c-line-soft);
  white-space: nowrap;
  cursor: cell;
  outline: none;
}

.cell--tentative {
  background-image: repeating-linear-gradient(135deg, rgb(255 255 255 / 0.18) 0 4px, transparent 4px 8px);
}

.cell--selected {
  box-shadow:
    inset 0 0 0 1px #fff,
    inset 0 0 0 999px rgb(0 0 60 / 0.28);
}

.cell--focus {
  box-shadow:
    inset 0 0 0 2px #fff,
    inset 0 0 0 4px var(--c-navy);
}

.cell--focus.cell--selected {
  box-shadow:
    inset 0 0 0 2px #fff,
    inset 0 0 0 4px var(--c-navy),
    inset 0 0 0 999px rgb(0 0 60 / 0.28);
}

.cell__label {
  font-size: 11.5px;
  font-weight: 600;
}

.cell__note {
  margin-left: 3px;
}

.cell__holiday {
  font-size: 11px;
}

.hint {
  margin: 0;
  font-size: 12.5px;
  color: var(--c-ink-subtle);
}
</style>
