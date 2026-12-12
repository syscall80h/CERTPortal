<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { ChevronDown } from 'lucide-vue-next'
import type { IncidentStatus } from '@/types/portal'
import { INCIDENT_STATUSES, STATUS_LABELS } from '@/domain/incident'

const props = defineProps<{ status: IncidentStatus }>()
const emit = defineEmits<{ change: [status: IncidentStatus] }>()

const open = ref(false)
const root = ref<HTMLElement | null>(null)
const trigger = ref<HTMLButtonElement | null>(null)
const menu = ref<HTMLElement | null>(null)

function items(): HTMLButtonElement[] {
  return Array.from(menu.value?.querySelectorAll<HTMLButtonElement>('[role="menuitemradio"]') ?? [])
}

async function toggle(): Promise<void> {
  open.value = !open.value
  if (open.value) {
    await nextTick()
    const index = INCIDENT_STATUSES.indexOf(props.status)
    items()[index]?.focus()
  }
}

function closeMenu(returnFocus = true): void {
  open.value = false
  if (returnFocus) trigger.value?.focus()
}

function pick(status: IncidentStatus): void {
  closeMenu()
  if (status !== props.status) emit('change', status)
}

function onMenuKeydown(event: KeyboardEvent): void {
  const list = items()
  const index = list.indexOf(document.activeElement as HTMLButtonElement)
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    list[(index + 1) % list.length]?.focus()
  } else if (event.key === 'ArrowUp') {
    event.preventDefault()
    list[(index - 1 + list.length) % list.length]?.focus()
  } else if (event.key === 'Escape') {
    event.preventDefault()
    closeMenu()
  } else if (event.key === 'Tab') {
    closeMenu(false)
  }
}

function onDocumentPointerDown(event: PointerEvent): void {
  if (root.value && !root.value.contains(event.target as Node)) closeMenu(false)
}

watch(open, (isOpen) => {
  if (isOpen) document.addEventListener('pointerdown', onDocumentPointerDown)
  else document.removeEventListener('pointerdown', onDocumentPointerDown)
})

onBeforeUnmount(() => document.removeEventListener('pointerdown', onDocumentPointerDown))
</script>

<template>
  <div ref="root" class="status-menu">
    <button
      ref="trigger"
      type="button"
      class="trigger"
      :class="`trigger--${status}`"
      aria-haspopup="menu"
      :aria-expanded="open"
      aria-label="Change status"
      @click="toggle"
    >
      <span class="dot" aria-hidden="true" />{{ STATUS_LABELS[status] }}
      <ChevronDown :size="14" class="trigger__chevron" aria-hidden="true" />
    </button>

    <div v-if="open" ref="menu" class="menu" role="menu" aria-label="Change status" @keydown="onMenuKeydown">
      <p class="menu__title" aria-hidden="true">Change status</p>
      <button
        v-for="option in INCIDENT_STATUSES"
        :key="option"
        type="button"
        role="menuitemradio"
        :aria-checked="option === status"
        class="menu__item"
        :class="[`menu__item--${option}`, { 'menu__item--current': option === status }]"
        tabindex="-1"
        @click="pick(option)"
      >
        <span class="dot" aria-hidden="true" />{{ STATUS_LABELS[option] }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.status-menu {
  position: relative;
}

.trigger {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 9px 13px;
  border: 1px solid var(--c-line);
  border-radius: var(--radius);
  background: var(--c-surface);
  font-size: 13px;
  font-weight: 600;
  transition: border-color 150ms var(--ease-out);
}

.trigger:hover {
  border-color: var(--c-blue);
}

.trigger__chevron {
  opacity: 0.55;
}

.dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--fg);
}

.menu {
  position: absolute;
  right: 0;
  top: calc(100% + 6px);
  z-index: 30;
  width: 216px;
  padding: 6px;
  background: var(--c-surface);
  border: 1px solid var(--c-line);
  border-radius: 10px;
  box-shadow: var(--shadow-pop);
  animation: fade-in 140ms var(--ease-out);
}

.menu__title {
  margin: 0;
  padding: 7px 9px;
  font-size: 10.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: var(--c-ink-subtle);
}

.menu__item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 8px 9px;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  font-size: 13px;
  text-align: left;
}

.menu__item:hover,
.menu__item:focus-visible {
  background: var(--c-blue-50);
  outline: none;
}

.menu__item--current {
  font-weight: 600;
}

.trigger--new,
.menu__item--new { --fg: var(--c-new-fg); }
.trigger--ongoing,
.menu__item--ongoing { --fg: var(--c-ongoing-fg); }
.trigger--pending,
.menu__item--pending { --fg: var(--c-pending-fg); }
.trigger--cleaning,
.menu__item--cleaning { --fg: var(--c-cleaning-fg); }
.trigger--billing,
.menu__item--billing { --fg: var(--c-billing-fg); }
</style>
