<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { CircleAlert, ScrollText } from 'lucide-vue-next'
import type { AuditEvent } from '@/types/portal'
import { auditApi } from '@/services/api'
import { errorMessage } from '@/services/http'
import { formatDayTime } from '@/domain/format'
import PanelCard from '@/components/ui/PanelCard.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import LoadingSkeleton from '@/components/ui/LoadingSkeleton.vue'

const LIMIT = 500

const events = ref<AuditEvent[]>([])
const eventTypes = ref<string[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')
const loadError = ref('')
const filters = reactive({ from: '', to: '', actor: '', event: '' })

/** "auth.login" and "auth.logout" share the "auth." family, offered as a filter of its own. */
const families = computed(() => [...new Set(eventTypes.value.map((type) => `${type.split('.')[0]}.`))])

async function load(): Promise<void> {
  state.value = 'loading'
  try {
    const [list, types] = await Promise.all([
      auditApi.list({
        from: filters.from || undefined,
        to: filters.to || undefined,
        actor: filters.actor.trim() || undefined,
        event: filters.event || undefined,
        limit: LIMIT,
      }),
      auditApi.eventTypes(),
    ])
    events.value = list
    eventTypes.value = types
    state.value = 'ready'
  } catch (error) {
    loadError.value = errorMessage(error)
    state.value = 'error'
  }
}

onMounted(load)

function clearFilters(): void {
  Object.assign(filters, { from: '', to: '', actor: '', event: '' })
  void load()
}

function describe(detail: Record<string, unknown>): string {
  return Object.entries(detail)
    .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(', ') : String(value)}`)
    .join(' · ')
}

function isAlert(event: AuditEvent): boolean {
  return event.event.startsWith('auth.break_glass') || /failed|denied|locked/.test(event.event)
}
</script>

<template>
  <PanelCard title="Audit log" description="Sign-ins, break-glass use and administration changes. Kept for one year." flush>
    <form class="filters" @submit.prevent="load">
      <div class="field">
        <label for="audit-from" class="field__label">From</label>
        <input id="audit-from" v-model="filters.from" class="input" type="date" />
      </div>
      <div class="field">
        <label for="audit-to" class="field__label">To</label>
        <input id="audit-to" v-model="filters.to" class="input" type="date" />
      </div>
      <div class="field">
        <label for="audit-actor" class="field__label">User</label>
        <input id="audit-actor" v-model="filters.actor" class="input" maxlength="200" placeholder="Part of a username" />
      </div>
      <div class="field">
        <label for="audit-event" class="field__label">Type</label>
        <select id="audit-event" v-model="filters.event" class="select">
          <option value="">All types</option>
          <optgroup label="Families">
            <option v-for="family in families" :key="family" :value="family">{{ family }}*</option>
          </optgroup>
          <optgroup label="Types">
            <option v-for="type in eventTypes" :key="type" :value="type">{{ type }}</option>
          </optgroup>
        </select>
      </div>
      <div class="filters__actions">
        <BaseButton type="submit" variant="primary" size="sm">Apply</BaseButton>
        <button type="button" class="link-button" @click="clearFilters">Clear</button>
      </div>
    </form>

    <LoadingSkeleton v-if="state === 'loading'" :rows="5" />
    <EmptyState v-else-if="state === 'error'" :icon="CircleAlert" title="The audit log could not be loaded" :description="loadError">
      <BaseButton @click="load">Retry</BaseButton>
    </EmptyState>
    <EmptyState v-else-if="events.length === 0" :icon="ScrollText" title="No event matches these filters" />
    <div v-else class="table-scroll">
      <table class="data-table audit">
        <caption class="visually-hidden">Audit events, newest first</caption>
        <thead>
          <tr>
            <th scope="col" class="audit__when">When</th>
            <th scope="col" class="audit__who">User</th>
            <th scope="col" class="audit__event">Event</th>
            <th scope="col">Details</th>
            <th scope="col" class="audit__ip">IP</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="event in events" :key="event.id">
            <td class="mono audit__nowrap">{{ formatDayTime(event.at) }}</td>
            <td class="audit__nowrap">{{ event.actorLabel }}</td>
            <td class="mono" :class="{ 'audit__event--alert': isAlert(event) }">{{ event.event }}</td>
            <td class="audit__detail">{{ describe(event.detail) }}</td>
            <td class="mono audit__nowrap">{{ event.ip ?? '' }}</td>
          </tr>
        </tbody>
      </table>
      <p v-if="events.length === LIMIT" class="audit__more">
        Showing the latest {{ LIMIT }} events. Narrow the dates to see older ones.
      </p>
    </div>
  </PanelCard>
</template>

<style scoped>
.filters {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: 10px 12px;
  padding: 14px 18px;
  border-bottom: 1px solid var(--c-line-soft);
}

.filters .field {
  width: 170px;
}

.filters__actions {
  display: flex;
  align-items: center;
  gap: 12px;
  padding-bottom: 4px;
}

.audit {
  min-width: 860px;
}

.audit__when {
  width: 130px;
}

.audit__who {
  width: 150px;
}

.audit__event {
  width: 210px;
}

.audit__ip {
  width: 130px;
}

.audit__nowrap {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.audit__event--alert {
  color: var(--c-danger-fg);
  font-weight: 600;
}

.audit__detail {
  color: var(--c-ink-muted);
  overflow-wrap: anywhere;
}

.audit__more {
  margin: 0;
  padding: 12px 18px;
  font-size: 12px;
  color: var(--c-ink-subtle);
}
</style>
