<script setup lang="ts">
import { ArrowRight } from 'lucide-vue-next'
import type { CaseDetail, Incident, IncidentStatus } from '@/types/portal'
import { PROCESS_STEPS, nextStepLabel, sourcesOf } from '@/domain/incident'
import { formatDate, formatRelative } from '@/domain/format'
import { useNow } from '@/composables/useNow'
import { useIncidentCommands } from '@/composables/useIncidentCommands'
import { usePortalStore } from '@/stores/portal'
import PriorityTag from '@/components/ui/PriorityTag.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import StatusMenu from './StatusMenu.vue'

const props = defineProps<{ incident: Incident; canEdit: boolean }>()
const emit = defineEmits<{ changed: [detail: CaseDetail | undefined] }>()

const now = useNow()
const store = usePortalStore()
const commands = useIncidentCommands()

async function setStatus(status: IncidentStatus): Promise<void> {
  emit('changed', await commands.setStatus(props.incident.id, status))
}

async function advance(): Promise<void> {
  emit('changed', await commands.advance(props.incident.id))
}
</script>

<template>
  <section class="summary" aria-label="Case summary">
    <div class="summary__main">
      <div class="summary__tags">
        <span class="summary__id mono">{{ incident.reference }}</span>
        <PriorityTag :priority="incident.priority" />
        <template v-for="source in sourcesOf(incident, store.integrations.ticketLinks)" :key="source.label">
          <a v-if="source.url" :href="source.url" class="source mono" target="_blank" rel="noopener noreferrer">
            {{ source.text }}
          </a>
          <span v-else class="source mono">{{ source.text }}</span>
        </template>
      </div>
      <h2 class="summary__title">{{ incident.codename }}</h2>
      <p class="summary__meta">
        {{ incident.client.name }} · {{ incident.incidentType }} · opened {{ formatDate(incident.openedOn) }} · last activity
        {{ formatRelative(incident.lastActivityAt, now) }}
      </p>
      <ul v-if="incident.drpsTags.length" class="drps" aria-label="DRPS tags">
        <li v-for="tag in incident.drpsTags" :key="tag" class="drps__tag">DRPS · {{ tag }}</li>
      </ul>
    </div>

    <div class="summary__controls">
      <template v-if="canEdit">
        <StatusMenu :status="incident.status" @change="setStatus" />
        <BaseButton v-if="incident.stepIndex < PROCESS_STEPS.length - 1" variant="primary" @click="advance">
          Advance <ArrowRight :size="14" aria-hidden="true" /> {{ nextStepLabel(incident) }}
        </BaseButton>
      </template>
      <StatusBadge v-else :status="incident.status" />
    </div>
  </section>
</template>

<style scoped>
.summary {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 18px;
  padding: 18px 20px;
  background: var(--c-surface);
  border: 1px solid var(--c-line);
  border-radius: var(--radius-card);
}

.summary__main {
  flex: 1;
  min-width: 260px;
}

.summary__tags {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 9px;
}

.summary__id {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--c-blue);
}

.source {
  padding: 2px 8px;
  border: 1px solid var(--c-line);
  border-radius: 5px;
  background: var(--c-surface-sunken);
  font-size: 11px;
  font-weight: 600;
  color: var(--c-ink-muted);
}

a.source:hover {
  border-color: var(--c-blue-300);
  color: var(--c-blue);
  text-decoration: none;
}

.summary__title {
  margin-top: 7px;
  font-size: 23px;
  letter-spacing: -0.025em;
}

.summary__meta {
  margin: 4px 0 0;
  font-size: 13px;
  color: var(--c-ink-muted);
}

.drps {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin: 12px 0 0;
  padding: 0;
  list-style: none;
}

.drps__tag {
  padding: 3px 9px;
  border-radius: var(--radius-pill);
  background: var(--c-blue-100);
  font-size: 11.5px;
  font-weight: 500;
  color: var(--c-ink-muted);
}

.summary__controls {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 9px;
}
</style>
