<script setup lang="ts">
import { ArrowRight, SearchX } from 'lucide-vue-next'
import type { Incident } from '@/types/portal'
import { PROCESS_STEPS, nextStepLabel } from '@/domain/incident'
import { formatRelative } from '@/domain/format'
import { useNow } from '@/composables/useNow'
import { useIncidentCommands } from '@/composables/useIncidentCommands'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import PriorityTag from '@/components/ui/PriorityTag.vue'
import HoursMeter from '@/components/ui/HoursMeter.vue'
import PersonAvatar from '@/components/ui/PersonAvatar.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import BaseButton from '@/components/ui/BaseButton.vue'

withDefaults(
  defineProps<{
    incidents: Incident[]
    /** Show the next step as a button that advances the case (leads; analysts on their own cases are checked by the API). */
    canAdvance?: boolean
    caption: string
  }>(),
  { canAdvance: false },
)

const emit = defineEmits<{ resetFilters: [] }>()

const now = useNow()
const commands = useIncidentCommands()
</script>

<template>
  <div class="table-scroll">
    <table class="data-table incidents">
      <caption class="visually-hidden">{{ caption }}</caption>
      <colgroup>
        <col class="col-incident" />
        <col class="col-updated" />
        <col class="col-status" />
        <col class="col-hours" />
        <col class="col-lead" />
        <col class="col-next" />
      </colgroup>
      <thead>
        <tr>
          <th scope="col">Incident</th>
          <th scope="col">Last update</th>
          <th scope="col">Status</th>
          <th scope="col">Hours</th>
          <th scope="col">Lead</th>
          <th scope="col">Next step</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="incident in incidents" :key="incident.id" class="row">
          <td>
            <div class="incident__ids">
              <span class="incident__id mono">{{ incident.reference }}</span>
              <PriorityTag :priority="incident.priority" />
            </div>
            <RouterLink :to="{ name: 'incident', params: { id: incident.id } }" class="incident__link">
              {{ incident.codename }}
            </RouterLink>
            <div class="incident__meta">{{ incident.client.name }} · {{ incident.incidentType }}</div>
          </td>
          <td class="muted">{{ formatRelative(incident.lastActivityAt, now) }}</td>
          <td><StatusBadge :status="incident.status" /></td>
          <td><HoursMeter :used="incident.hoursWeighted" :budget="incident.hoursBudget" /></td>
          <td>
            <div v-if="incident.lead" class="lead">
              <PersonAvatar :name="incident.lead.name" />
              <span class="lead__name">{{ incident.lead.name }}</span>
            </div>
            <span v-else class="muted">Unassigned</span>
          </td>
          <td>
            <span v-if="incident.stepIndex >= PROCESS_STEPS.length - 1" class="next-step">Last step</span>
            <button
              v-else-if="canAdvance"
              type="button"
              class="advance"
              :aria-label="`Advance ${incident.codename} to ${nextStepLabel(incident)}`"
              @click="commands.advance(incident.id)"
            >
              {{ nextStepLabel(incident) }}
              <ArrowRight :size="13" aria-hidden="true" />
            </button>
            <span v-else class="next-step">{{ nextStepLabel(incident) }}</span>
          </td>
        </tr>
      </tbody>
    </table>

    <EmptyState
      v-if="incidents.length === 0"
      :icon="SearchX"
      title="No incidents match"
      description="Adjust the status filter or the search."
    >
      <BaseButton @click="emit('resetFilters')">Reset filters</BaseButton>
    </EmptyState>
  </div>
</template>

<style scoped>
.incidents {
  min-width: 760px;
}

.col-incident { width: 28%; }
.col-updated { width: 13%; }
.col-status { width: 14%; }
.col-hours { width: 14%; }
.col-lead { width: 15%; }
.col-next { width: 16%; }

.incidents td {
  padding-top: 13px;
  padding-bottom: 13px;
}

.row {
  position: relative;
}

.incident__ids {
  display: flex;
  align-items: center;
  gap: 8px;
}

.incident__id {
  font-size: 12px;
  font-weight: 500;
  color: var(--c-blue);
}

/* The codename link covers the whole row so any click opens the case. */
.incident__link {
  display: block;
  margin-top: 3px;
  font-size: 13.5px;
  font-weight: 600;
  color: var(--c-ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.incident__link::after {
  content: '';
  position: absolute;
  inset: 0;
}

.incident__link:hover {
  color: var(--c-blue);
  text-decoration: none;
}

.incident__link:focus-visible {
  outline: none;
}

.incident__link:focus-visible::after {
  outline: 2px solid var(--c-blue);
  outline-offset: -2px;
  border-radius: 4px;
}

.incident__meta {
  font-size: 12px;
  color: var(--c-ink-subtle);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.muted {
  font-size: 12.5px;
  color: var(--c-ink-muted);
}

.lead {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.lead__name {
  font-size: 12.5px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.advance {
  position: relative;
  z-index: 1;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border: 1px solid var(--c-blue-200);
  border-radius: var(--radius-sm);
  background: var(--c-surface);
  font-size: 12px;
  font-weight: 600;
  color: var(--c-ink);
  transition:
    border-color 150ms var(--ease-out),
    color 150ms var(--ease-out);
}

.advance:hover {
  border-color: var(--c-blue);
  color: var(--c-blue);
}

.advance svg {
  opacity: 0.6;
}

.next-step {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--c-ink-muted);
}
</style>
