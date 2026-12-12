<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { CircleAlert, ExternalLink, Inbox } from 'lucide-vue-next'
import type { CaseDetail, CasePrefill, ExternalTicket } from '@/types/portal'
import { integrationsApi } from '@/services/api'
import { errorMessage } from '@/services/http'
import { formatDate } from '@/domain/format'
import PanelCard from '@/components/ui/PanelCard.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import LoadingSkeleton from '@/components/ui/LoadingSkeleton.vue'
import CaseFormDrawer from '@/components/case/CaseFormDrawer.vue'

const router = useRouter()
const tickets = ref<ExternalTicket[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')
const loadError = ref('')

const tool = ref<'all' | 'rtir' | 'iris'>('all')
const search = ref('')
const showLinked = ref(false)
const prefill = ref<CasePrefill | null>(null)

const TOOL_LABELS = { rtir: 'RTIR', iris: 'DFIR-IRIS' } as const

async function load(): Promise<void> {
  state.value = 'loading'
  try {
    tickets.value = await integrationsApi.tickets()
    state.value = 'ready'
  } catch (error) {
    loadError.value = errorMessage(error)
    state.value = 'error'
  }
}

onMounted(load)

const visible = computed(() => {
  const needle = search.value.trim().toLowerCase()
  return tickets.value.filter(
    (ticket) =>
      (tool.value === 'all' || ticket.kind === tool.value) &&
      (showLinked.value || ticket.linkedCaseId === null) &&
      (!needle ||
        [ticket.externalId, ticket.title, ticket.client, ticket.owner, ticket.classification].some((value) =>
          value.toLowerCase().includes(needle),
        )),
  )
})

function importTicket(ticket: ExternalTicket): void {
  prefill.value = {
    clientName: ticket.client || undefined,
    incidentType: ticket.classification || undefined,
    rtirTicketId: ticket.kind === 'rtir' ? ticket.externalId : undefined,
    irisCaseId: ticket.kind === 'iris' ? ticket.externalId : undefined,
  }
}

async function imported(detail: CaseDetail): Promise<void> {
  prefill.value = null
  await router.push({ name: 'incident', params: { id: detail.id } })
}
</script>

<template>
  <div class="import">
    <div class="import__toolbar">
      <label class="visually-hidden" for="import-tool">Tool</label>
      <select id="import-tool" v-model="tool" class="select import__tool">
        <option value="all">RTIR and DFIR-IRIS</option>
        <option value="rtir">RTIR only</option>
        <option value="iris">DFIR-IRIS only</option>
      </select>
      <label class="visually-hidden" for="import-search">Search</label>
      <input
        id="import-search"
        v-model="search"
        class="input import__search"
        type="search"
        placeholder="Search id, title, client, owner…"
      />
      <label class="check">
        <input v-model="showLinked" type="checkbox" />
        Show tickets already linked to a case
      </label>
      <p class="import__count" aria-live="polite">{{ visible.length }} of {{ tickets.length }}</p>
    </div>

    <PanelCard flush>
      <LoadingSkeleton v-if="state === 'loading'" :rows="5" />
      <EmptyState
        v-else-if="state === 'error'"
        :icon="CircleAlert"
        title="The tickets could not be loaded"
        :description="loadError"
      >
        <BaseButton @click="load">Retry</BaseButton>
      </EmptyState>
      <EmptyState
        v-else-if="tickets.length === 0"
        :icon="Inbox"
        title="Nothing synchronised yet"
        description="An administrator connects RTIR or DFIR-IRIS in Admin › Connections. Tickets appear here after the next synchronisation."
      />
      <EmptyState
        v-else-if="visible.length === 0"
        :icon="Inbox"
        title="No ticket matches"
        description="Change the filters, or show the tickets already linked to a case."
      />
      <div v-else class="table-scroll">
        <table class="data-table tickets">
          <caption class="visually-hidden">Tickets read from RTIR and DFIR-IRIS</caption>
          <thead>
            <tr>
              <th scope="col" class="tickets__ref">Ticket</th>
              <th scope="col">Title</th>
              <th scope="col">Client</th>
              <th scope="col">Classification</th>
              <th scope="col">Owner</th>
              <th scope="col" class="tickets__date">Opened</th>
              <th scope="col" class="tickets__status">Status</th>
              <th scope="col" class="tickets__action"><span class="visually-hidden">Action</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="ticket in visible" :key="ticket.id">
              <td>
                <a :href="ticket.url" target="_blank" rel="noopener noreferrer" class="ticket-link">
                  <span class="mono">{{ TOOL_LABELS[ticket.kind] }} #{{ ticket.externalId }}</span>
                  <ExternalLink :size="12" aria-hidden="true" />
                  <span class="visually-hidden">(opens {{ ticket.connectionName }})</span>
                </a>
                <span class="tickets__connection">{{ ticket.connectionName }}</span>
              </td>
              <td class="tickets__title">{{ ticket.title || '—' }}</td>
              <td>{{ ticket.client || '—' }}</td>
              <td>{{ ticket.classification || '—' }}</td>
              <td>{{ ticket.owner || '—' }}</td>
              <td class="mono">{{ ticket.openedAt ? formatDate(ticket.openedAt) : '—' }}</td>
              <td>{{ ticket.status }}</td>
              <td class="tickets__action">
                <RouterLink
                  v-if="ticket.linkedCaseId !== null"
                  :to="{ name: 'incident', params: { id: ticket.linkedCaseId } }"
                  class="link-button"
                >
                  Open case
                </RouterLink>
                <BaseButton v-else size="sm" @click="importTicket(ticket)">Import</BaseButton>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </PanelCard>

    <CaseFormDrawer :open="prefill !== null" :prefill="prefill ?? undefined" @close="prefill = null" @saved="imported" />
  </div>
</template>

<style scoped>
.import {
  display: flex;
  flex-direction: column;
  gap: 16px;
  animation: fade-in 250ms var(--ease-out);
}

.import__toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px 14px;
}

.import__tool {
  width: auto;
}

.import__search {
  width: 280px;
  max-width: 100%;
}

.import__count {
  margin: 0 0 0 auto;
  font-size: 12.5px;
  color: var(--c-ink-subtle);
}

.tickets {
  min-width: 960px;
}

.tickets__ref {
  width: 150px;
}

.tickets__date {
  width: 110px;
}

.tickets__status {
  width: 100px;
}

.tickets__action {
  width: 110px;
  text-align: right;
}

.ticket-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-weight: 600;
}

.tickets__connection {
  display: block;
  margin-top: 2px;
  font-size: 11px;
  color: var(--c-ink-subtle);
}

.tickets__title {
  font-weight: 500;
  color: var(--c-ink);
}
</style>
