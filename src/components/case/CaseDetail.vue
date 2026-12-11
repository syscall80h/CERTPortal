<script setup lang="ts">
import { computed, onMounted, ref, toRef } from 'vue'
import { storeToRefs } from 'pinia'
import { CircleAlert } from 'lucide-vue-next'
import type { CaseDetails, Incident } from '@/types/portal'
import { usePortalStore } from '@/stores/portal'
import { getPortalService } from '@/services/portalService'
import { useActionDrawer } from '@/composables/useActionDrawer'
import { useCaseActions, type CaseAction } from '@/composables/useCaseActions'
import PanelCard from '@/components/ui/PanelCard.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import DocumentsTable from '@/components/reports/DocumentsTable.vue'
import CollectorAlert from './CollectorAlert.vue'
import CaseSummary from './CaseSummary.vue'
import CaseActionsPanel from './CaseActionsPanel.vue'
import CaseTeamPanel from './CaseTeamPanel.vue'
import HoursPanel from './HoursPanel.vue'
import TimelinePanel from './TimelinePanel.vue'
import ProcessSteps from './ProcessSteps.vue'
import ActivityLog from './ActivityLog.vue'

const props = defineProps<{ incident: Incident }>()

const store = usePortalStore()
const { collector } = storeToRefs(store)
const drawer = useActionDrawer()
const { actions, reassign } = useCaseActions(toRef(props, 'incident'))

const documents = computed(() => store.documentsForCase(props.incident.id))
const drawerContext = computed(() => `${props.incident.id} · ${props.incident.codename}`)

const details = ref<CaseDetails | null>(null)
const detailsState = ref<'loading' | 'ready' | 'error'>('loading')

/** Analysts, timeline and activity come from a second, per-case request. */
async function loadDetails(): Promise<void> {
  detailsState.value = 'loading'
  try {
    details.value = await getPortalService().fetchCaseDetails(props.incident.id)
    detailsState.value = 'ready'
  } catch {
    detailsState.value = 'error'
  }
}

onMounted(loadDetails)

function openAction(action: CaseAction): void {
  drawer.open(action.drawer, drawerContext.value)
}

function openActionById(id: string): void {
  const action = actions.value.find((item) => item.id === id)
  if (action) openAction(action)
}
</script>

<template>
  <div class="case">
    <CollectorAlert v-if="collector && !collector.online" :collector="collector" />

    <CaseSummary :incident="incident" />

    <div class="case__columns">
      <div class="case__side">
        <CaseActionsPanel :actions="actions" @select="openAction" />
        <CaseTeamPanel
          v-if="details"
          :incident="incident"
          :analysts="details.analysts"
          @reassign="drawer.open(reassign, drawerContext)"
        />
      </div>

      <div class="case__main">
        <div class="case__charts">
          <HoursPanel :incident="incident" class="case__hours" />
          <TimelinePanel
            v-if="details"
            :timeline="details.timeline"
            :days-open="incident.daysOpen"
            class="case__timeline"
            @export="openActionById('export-timeline')"
          />
          <PanelCard v-else title="Timeline" class="case__timeline">
            <div v-if="detailsState === 'loading'" class="placeholder" aria-busy="true" aria-label="Loading timeline" />
            <EmptyState v-else :icon="CircleAlert" title="Case details could not be loaded">
              <BaseButton size="sm" @click="loadDetails">Retry</BaseButton>
            </EmptyState>
          </PanelCard>
        </div>

        <ProcessSteps :incident="incident" />

        <PanelCard title="Reports & documents" flush>
          <template #actions>
            <BaseButton size="sm" @click="openActionById('generate-report')">Generate report</BaseButton>
          </template>
          <DocumentsTable :documents="documents" caption="Case reports and documents" />
        </PanelCard>

        <ActivityLog v-if="details" :entries="details.activity" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.case {
  display: flex;
  flex-direction: column;
  gap: 18px;
  animation: fade-in 250ms var(--ease-out);
}

.case__columns {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 18px;
}

.case__side {
  flex: 1 1 300px;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.case__main {
  flex: 3 1 560px;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.case__charts {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
}

.case__hours {
  flex: 1 1 260px;
}

.case__timeline {
  flex: 1.6 1 320px;
}

.placeholder {
  height: 190px;
  border-radius: 8px;
  background: var(--c-blue-50);
}
</style>
