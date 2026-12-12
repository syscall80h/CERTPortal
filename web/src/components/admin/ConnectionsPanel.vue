<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { CircleAlert, Pencil, Plug, Plus, RefreshCw, Trash2 } from 'lucide-vue-next'
import type { Connection } from '@/types/portal'
import { integrationsApi } from '@/services/api'
import { errorMessage } from '@/services/http'
import { formatRelative } from '@/domain/format'
import { useNow } from '@/composables/useNow'
import { useToast } from '@/composables/useToast'
import { usePortalStore } from '@/stores/portal'
import PanelCard from '@/components/ui/PanelCard.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import LoadingSkeleton from '@/components/ui/LoadingSkeleton.vue'
import SoftTag from '@/components/ui/SoftTag.vue'
import ConnectionDrawer from './ConnectionDrawer.vue'
import { KIND_LABELS } from './kinds'

const store = usePortalStore()
const toast = useToast()
const now = useNow()

const connections = ref<Connection[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')
const loadError = ref('')
const pending = ref<Record<number, 'test' | 'sync' | 'delete'>>({})
const drawer = ref<{ connection: Connection | null } | null>(null)

async function load(): Promise<void> {
  try {
    connections.value = await integrationsApi.list()
    state.value = 'ready'
  } catch (error) {
    loadError.value = errorMessage(error)
    state.value = 'error'
  }
}

onMounted(load)

function replace(updated: Connection): void {
  const exists = connections.value.some((item) => item.id === updated.id)
  connections.value = exists
    ? connections.value.map((item) => (item.id === updated.id ? updated : item))
    : [...connections.value, updated]
}

/** Status tags read from the last test and the last synchronisation, the latest one winning. */
function health(connection: Connection): { tone: 'success' | 'warn' | 'neutral'; label: string } {
  if (!connection.enabled) return { tone: 'neutral', label: 'Disabled' }
  const results = [
    { at: connection.lastTestAt, ok: connection.lastTestOk },
    { at: connection.lastSyncAt, ok: connection.lastSyncOk },
  ].filter((result) => result.at)
  if (!results.length) return { tone: 'neutral', label: 'Never tested' }
  const latest = results.sort((a, b) => b.at!.localeCompare(a.at!))[0]!
  return latest.ok ? { tone: 'success', label: 'OK' } : { tone: 'warn', label: 'Error' }
}

async function act(connection: Connection, action: 'test' | 'sync'): Promise<void> {
  pending.value = { ...pending.value, [connection.id]: action }
  try {
    const updated = await integrationsApi[action](connection.id)
    replace(updated)
    const ok = action === 'test' ? updated.lastTestOk : updated.lastSyncOk
    const message = action === 'test' ? updated.lastTestMessage : updated.lastSyncMessage
    toast.show(`${updated.name}: ${message}`, ok ? 'success' : 'error')
    if (action === 'sync') await store.refreshIntegrations().catch(() => undefined)
  } catch (error) {
    toast.show(errorMessage(error), 'error')
  } finally {
    const { [connection.id]: _done, ...rest } = pending.value
    pending.value = rest
  }
}

async function remove(connection: Connection): Promise<void> {
  if (!window.confirm(`Delete the connection "${connection.name}"? The tickets read from it are removed from the portal.`)) return
  pending.value = { ...pending.value, [connection.id]: 'delete' }
  try {
    await integrationsApi.remove(connection.id)
    connections.value = connections.value.filter((item) => item.id !== connection.id)
    toast.show(`${connection.name} deleted`)
    await store.refreshIntegrations().catch(() => undefined)
  } catch (error) {
    toast.show(errorMessage(error), 'error')
  } finally {
    const { [connection.id]: _done, ...rest } = pending.value
    pending.value = rest
  }
}

async function onSaved(saved: Connection): Promise<void> {
  drawer.value = null
  replace(saved)
  await store.refreshIntegrations().catch(() => undefined)
}
</script>

<template>
  <PanelCard
    title="Tool connections"
    description="RTIR, DFIR-IRIS and Velociraptor, read every 5 minutes. Nothing is ever written to the tools."
    flush
  >
    <template #actions>
      <BaseButton variant="primary" size="sm" @click="drawer = { connection: null }">
        <Plus :size="14" aria-hidden="true" />Add connection
      </BaseButton>
    </template>

    <LoadingSkeleton v-if="state === 'loading'" :rows="3" />
    <EmptyState v-else-if="state === 'error'" :icon="CircleAlert" title="Connections could not be loaded" :description="loadError">
      <BaseButton @click="load">Retry</BaseButton>
    </EmptyState>
    <EmptyState
      v-else-if="connections.length === 0"
      :icon="Plug"
      title="No connection yet"
      description="Add RTIR to import incidents and classifications, DFIR-IRIS to import cases, and Velociraptor to follow the collector."
    />
    <div v-else class="table-scroll">
      <table class="data-table connections">
        <caption class="visually-hidden">Tool connections</caption>
        <thead>
          <tr>
            <th scope="col" class="connections__name">Connection</th>
            <th scope="col" class="connections__state">State</th>
            <th scope="col">Last test</th>
            <th scope="col">Last synchronisation</th>
            <th scope="col" class="connections__actions"><span class="visually-hidden">Actions</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="connection in connections" :key="connection.id">
            <td>
              <p class="connection__name">{{ connection.name }}</p>
              <p class="connection__meta">
                <span class="connection__kind">{{ KIND_LABELS[connection.kind] }}</span>
                <span class="mono">{{ connection.baseUrl }}</span>
              </p>
            </td>
            <td>
              <SoftTag :tone="health(connection).tone">{{ health(connection).label }}</SoftTag>
            </td>
            <td class="result">
              <template v-if="connection.lastTestAt">
                <p class="result__when">{{ formatRelative(connection.lastTestAt, now) }}</p>
                <p class="result__message" :class="{ 'result__message--error': !connection.lastTestOk }">
                  {{ connection.lastTestMessage }}
                </p>
              </template>
              <span v-else class="result__none">Never</span>
            </td>
            <td class="result">
              <template v-if="connection.lastSyncAt">
                <p class="result__when">{{ formatRelative(connection.lastSyncAt, now) }}</p>
                <p class="result__message" :class="{ 'result__message--error': !connection.lastSyncOk }">
                  {{ connection.lastSyncMessage }}
                </p>
              </template>
              <span v-else class="result__none">Never</span>
            </td>
            <td class="connections__actions">
              <div class="actions">
                <BaseButton size="sm" :disabled="Boolean(pending[connection.id])" @click="act(connection, 'test')">
                  {{ pending[connection.id] === 'test' ? 'Testing…' : 'Test' }}
                </BaseButton>
                <BaseButton
                  size="sm"
                  :disabled="Boolean(pending[connection.id]) || !connection.enabled"
                  :title="connection.enabled ? 'Synchronise now' : 'Enable the connection first'"
                  @click="act(connection, 'sync')"
                >
                  <RefreshCw :size="13" aria-hidden="true" :class="{ spin: pending[connection.id] === 'sync' }" />
                  Sync now
                </BaseButton>
                <button
                  type="button"
                  class="icon-button"
                  :aria-label="`Edit ${connection.name}`"
                  title="Edit"
                  :disabled="Boolean(pending[connection.id])"
                  @click="drawer = { connection }"
                >
                  <Pencil :size="14" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  class="icon-button"
                  :aria-label="`Delete ${connection.name}`"
                  title="Delete"
                  :disabled="Boolean(pending[connection.id])"
                  @click="remove(connection)"
                >
                  <Trash2 :size="14" aria-hidden="true" />
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <ConnectionDrawer :open="drawer !== null" :connection="drawer?.connection" @close="drawer = null" @saved="onSaved" />
  </PanelCard>
</template>

<style scoped>
.connections {
  min-width: 920px;
}

.connections__name {
  width: 30%;
}

.connections__state {
  width: 120px;
}

.connections__actions {
  width: 260px;
}

.connection__name,
.connection__meta,
.result__when,
.result__message {
  margin: 0;
}

.connection__name {
  font-weight: 600;
  color: var(--c-ink);
}

.connection__meta {
  display: flex;
  gap: 8px;
  margin-top: 2px;
  font-size: 11.5px;
  color: var(--c-ink-subtle);
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.connection__kind {
  font-weight: 600;
}

.result__when {
  font-size: 12px;
  color: var(--c-ink-muted);
}

.result__message {
  margin-top: 2px;
  font-size: 11.5px;
  color: var(--c-ink-subtle);
  overflow-wrap: anywhere;
}

.result__message--error {
  color: var(--c-danger-fg);
}

.result__none {
  color: var(--c-ink-subtle);
}

.actions {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 6px;
}

.spin {
  animation: spin 900ms linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .spin {
    animation: none;
  }
}
</style>
