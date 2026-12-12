<script setup lang="ts">
import { computed, type Component } from 'vue'
import {
  Archive,
  ClipboardList,
  Clock,
  Download,
  FileText,
  FolderLock,
  Mail,
  PencilLine,
  Receipt,
} from 'lucide-vue-next'
import PanelCard from '@/components/ui/PanelCard.vue'

const props = defineProps<{ canEdit: boolean; canLogHours: boolean; closed: boolean }>()
const emit = defineEmits<{ edit: []; logHours: []; closeCase: [] }>()

interface Action {
  id: string
  icon: Component
  label: string
  hint: string
  tone: 'default' | 'danger'
  run?: () => void
}

const available = computed<Action[]>(() => [
  ...(props.canLogHours
    ? [{ id: 'hours', icon: Clock, label: 'Log hours', hint: 'Weighted against the budget', tone: 'default' as const, run: () => emit('logHours') }]
    : []),
  ...(props.canEdit
    ? [
        { id: 'edit', icon: PencilLine, label: 'Edit details', hint: 'Codename, type, contract, tool links', tone: 'default' as const, run: () => emit('edit') },
        ...(!props.closed
          ? [{ id: 'close', icon: Archive, label: 'Close the case', hint: 'Moves to cleaning, then billing', tone: 'danger' as const, run: () => emit('closeCase') }]
          : []),
      ]
    : []),
])

/** In the design, not in v1: shown so the team knows they are planned, never pretending to work. */
const comingSoon: Action[] = [
  { id: 'report', icon: FileText, label: 'Generate report', hint: 'Preliminary, interim or final', tone: 'default' },
  { id: 'timeline', icon: Download, label: 'Export timeline', hint: 'CSV, JSON or Timesketch', tone: 'default' },
  { id: 'plan', icon: ClipboardList, label: 'Create an action plan', hint: 'PDF shared with the client', tone: 'default' },
  { id: 'sftp', icon: FolderLock, label: 'Create an SFTP space', hint: 'Secure drop for deliverables', tone: 'default' },
  { id: 'email', icon: Mail, label: 'Automatic email', hint: 'Report, follow-up or closure', tone: 'default' },
  { id: 'wdn', icon: Receipt, label: 'Generate a WDN', hint: 'Work delivery note for billing', tone: 'default' },
]
</script>

<template>
  <PanelCard title="Actions" description="Operations available on this case">
    <ul class="actions">
      <li v-for="action in available" :key="action.id">
        <button type="button" class="action" @click="action.run?.()">
          <span class="action__icon" :class="`action__icon--${action.tone}`" aria-hidden="true">
            <component :is="action.icon" :size="14" :stroke-width="2" />
          </span>
          <span class="action__text">
            <span class="action__label">{{ action.label }}</span>
            <span class="action__hint">{{ action.hint }}</span>
          </span>
        </button>
      </li>
      <li v-for="action in comingSoon" :key="action.id">
        <button type="button" class="action action--soon" disabled :aria-describedby="`soon-${action.id}`">
          <span class="action__icon" aria-hidden="true">
            <component :is="action.icon" :size="14" :stroke-width="2" />
          </span>
          <span class="action__text">
            <span class="action__label">{{ action.label }}</span>
            <span class="action__hint">{{ action.hint }}</span>
          </span>
          <span :id="`soon-${action.id}`" class="soon">Soon</span>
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

.action:hover:not(:disabled) {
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
.action--soon {
  cursor: not-allowed;
  opacity: 0.62;
}

.soon {
  margin-left: auto;
  padding: 2px 7px;
  border-radius: var(--radius-pill);
  background: var(--c-blue-100);
  color: var(--c-ink-muted);
  font-size: 10.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
</style>
