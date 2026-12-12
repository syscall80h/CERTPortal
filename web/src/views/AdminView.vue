<script setup lang="ts">
import { computed, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ConnectionsPanel from '@/components/admin/ConnectionsPanel.vue'
import TaskTypesPanel from '@/components/admin/TaskTypesPanel.vue'
import AuditPanel from '@/components/admin/AuditPanel.vue'

const TABS = [
  { id: 'connections', label: 'Connections' },
  { id: 'task-types', label: 'Task types' },
  { id: 'audit', label: 'Audit log' },
] as const
type TabId = (typeof TABS)[number]['id']

const route = useRoute()
const router = useRouter()

const current = computed<TabId>(() => TABS.find((tab) => tab.id === route.query.tab)?.id ?? 'connections')

function select(id: TabId): void {
  void router.replace({ query: { ...route.query, tab: id } })
}

async function onKey(event: KeyboardEvent): Promise<void> {
  const step = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0
  if (!step) return
  event.preventDefault()
  const index = TABS.findIndex((tab) => tab.id === current.value)
  const next = TABS[(index + step + TABS.length) % TABS.length]!
  select(next.id)
  await nextTick()
  document.getElementById(`admin-tab-${next.id}`)?.focus()
}
</script>

<template>
  <div class="admin">
    <p class="admin__note">
      Team members are managed on the <RouterLink :to="{ name: 'team' }">Team</RouterLink> page; roles come from the
      directory groups.
    </p>
    <div class="tabs" role="tablist" aria-label="Administration" @keydown="onKey">
      <button
        v-for="tab in TABS"
        :id="`admin-tab-${tab.id}`"
        :key="tab.id"
        type="button"
        role="tab"
        class="tab"
        :class="{ 'tab--current': current === tab.id }"
        :aria-selected="current === tab.id"
        :aria-controls="`admin-panel-${tab.id}`"
        :tabindex="current === tab.id ? 0 : -1"
        @click="select(tab.id)"
      >
        {{ tab.label }}
      </button>
    </div>
    <div :id="`admin-panel-${current}`" role="tabpanel" :aria-labelledby="`admin-tab-${current}`">
      <ConnectionsPanel v-if="current === 'connections'" />
      <TaskTypesPanel v-else-if="current === 'task-types'" />
      <AuditPanel v-else />
    </div>
  </div>
</template>

<style scoped>
.admin {
  display: flex;
  flex-direction: column;
  gap: 16px;
  animation: fade-in 250ms var(--ease-out);
}

.admin__note {
  margin: 0;
  font-size: 12.5px;
  color: var(--c-ink-subtle);
}

.tabs {
  display: flex;
  gap: 4px;
  border-bottom: 1px solid var(--c-line);
}

.tab {
  margin-bottom: -1px;
  padding: 9px 14px;
  border: 0;
  border-bottom: 2px solid transparent;
  background: none;
  font-size: 13.5px;
  font-weight: 500;
  color: var(--c-ink-muted);
}

.tab:hover {
  color: var(--c-ink);
}

.tab--current {
  border-bottom-color: var(--c-blue);
  color: var(--c-ink);
  font-weight: 600;
}
</style>
