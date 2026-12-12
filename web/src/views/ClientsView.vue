<script setup lang="ts">
import { computed, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { Building2, Pencil, Plus, Trash2, UserPlus } from 'lucide-vue-next'
import type { Client, Contact } from '@/types/portal'
import { clientsApi } from '@/services/api'
import { errorMessage } from '@/services/http'
import { usePortalStore } from '@/stores/portal'
import { useSessionStore } from '@/stores/session'
import { useToast } from '@/composables/useToast'
import PanelCard from '@/components/ui/PanelCard.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import ContactDrawer from '@/components/team/ContactDrawer.vue'

const store = usePortalStore()
const session = useSessionStore()
const { clients, incidents } = storeToRefs(store)
const toast = useToast()

const canManage = computed(() => session.can('lead'))
const canAddClient = computed(() => session.can('analyst'))

const drawer = ref<{ client: Client; contact: Contact | null } | null>(null)

function caseCount(clientId: number): number {
  return incidents.value.filter((incident) => incident.client.id === clientId).length
}

async function addClient(): Promise<void> {
  const name = window.prompt('Client name')?.trim()
  if (!name) return
  try {
    await clientsApi.create(name)
    await store.refreshClients()
    toast.show(`${name} added`)
  } catch (error) {
    toast.show(errorMessage(error), 'error')
  }
}

async function renameClient(client: Client): Promise<void> {
  const name = window.prompt('New name', client.name)?.trim()
  if (!name || name === client.name) return
  try {
    await clientsApi.rename(client.id, name)
    await Promise.all([store.refreshClients(), store.load()])
    toast.show(`Renamed to ${name}`)
  } catch (error) {
    toast.show(errorMessage(error), 'error')
  }
}

async function removeContact(contact: Contact): Promise<void> {
  if (!window.confirm(`Delete ${contact.name}? They are also removed from the cases they follow.`)) return
  try {
    await clientsApi.deleteContact(contact.id)
    await store.refreshClients()
    toast.show(`${contact.name} deleted`)
  } catch (error) {
    toast.show(errorMessage(error), 'error')
  }
}

async function onSaved(): Promise<void> {
  drawer.value = null
  await store.refreshClients()
}
</script>

<template>
  <div class="clients">
    <div v-if="canAddClient" class="clients__toolbar">
      <BaseButton variant="primary" @click="addClient"><Plus :size="15" aria-hidden="true" />Add client</BaseButton>
    </div>

    <div v-if="clients.length === 0" class="clients__empty">
      <EmptyState :icon="Building2" title="No client yet" description="Clients are created here or when opening a new incident." />
    </div>

    <PanelCard
      v-for="client in clients"
      :key="client.id"
      flush
      :title="client.name"
      :meta="`${caseCount(client.id)} incident${caseCount(client.id) === 1 ? '' : 's'}`"
    >
      <template v-if="canManage" #actions>
        <button type="button" class="icon-button" :aria-label="`Rename ${client.name}`" @click="renameClient(client)">
          <Pencil :size="14" aria-hidden="true" />
        </button>
        <BaseButton size="sm" @click="drawer = { client, contact: null }">
          <UserPlus :size="14" aria-hidden="true" />Add contact
        </BaseButton>
      </template>
      <p v-if="client.contacts.length === 0" class="no-contact">No contact yet.</p>
      <div v-else class="table-scroll">
        <table class="data-table contacts">
          <caption class="visually-hidden">Contacts at {{ client.name }}</caption>
          <thead>
            <tr>
              <th scope="col">Name</th>
              <th scope="col">Role</th>
              <th scope="col">Email</th>
              <th scope="col">Phone</th>
              <th v-if="canManage" scope="col"><span class="visually-hidden">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="contact in client.contacts" :key="contact.id">
              <td class="strong">{{ contact.name }}</td>
              <td>{{ contact.title ?? '—' }}</td>
              <td>
                <a v-if="contact.email" :href="`mailto:${contact.email}`">{{ contact.email }}</a>
                <span v-else>—</span>
              </td>
              <td class="mono">{{ contact.phone ?? '—' }}</td>
              <td v-if="canManage" class="row-actions">
                <button type="button" class="icon-button" :aria-label="`Edit ${contact.name}`" @click="drawer = { client, contact }">
                  <Pencil :size="14" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  class="icon-button icon-button--danger"
                  :aria-label="`Delete ${contact.name}`"
                  @click="removeContact(contact)"
                >
                  <Trash2 :size="14" aria-hidden="true" />
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </PanelCard>

    <ContactDrawer
      :open="drawer !== null"
      :client-id="drawer?.client.id ?? 0"
      :client-name="drawer?.client.name ?? ''"
      :contact="drawer?.contact"
      @close="drawer = null"
      @saved="onSaved"
    />
  </div>
</template>

<style scoped>
.clients {
  display: flex;
  flex-direction: column;
  gap: 18px;
  animation: fade-in 250ms var(--ease-out);
}

.clients__toolbar {
  display: flex;
  justify-content: flex-end;
}

.clients__empty {
  background: var(--c-surface);
  border: 1px solid var(--c-line);
  border-radius: var(--radius-card);
}

.contacts {
  min-width: 560px;
}

.no-contact {
  margin: 0;
  padding: 14px 18px;
  font-size: 13px;
  color: var(--c-ink-subtle);
}

.strong {
  font-weight: 600;
}

.row-actions {
  white-space: nowrap;
  text-align: right;
}
</style>
