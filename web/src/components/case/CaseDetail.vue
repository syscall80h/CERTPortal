<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { CircleAlert } from 'lucide-vue-next'
import type { CaseDetail } from '@/types/portal'
import { casesApi } from '@/services/api'
import { errorMessage } from '@/services/http'
import { usePortalStore } from '@/stores/portal'
import { useSessionStore } from '@/stores/session'
import { canEditCase } from '@/domain/permissions'
import EmptyState from '@/components/ui/EmptyState.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import LoadingSkeleton from '@/components/ui/LoadingSkeleton.vue'
import TimeEntryDrawer from '@/components/hours/TimeEntryDrawer.vue'
import CaseSummary from './CaseSummary.vue'
import CaseActionsPanel from './CaseActionsPanel.vue'
import CaseTeamPanel from './CaseTeamPanel.vue'
import HoursPanel from './HoursPanel.vue'
import TimelinePanel from './TimelinePanel.vue'
import ProcessSteps from './ProcessSteps.vue'
import ActivityLog from './ActivityLog.vue'
import CaseFormDrawer from './CaseFormDrawer.vue'
import CaseTeamDrawer from './CaseTeamDrawer.vue'
import CaseContactsDrawer from './CaseContactsDrawer.vue'
import CloseCaseDrawer from './CloseCaseDrawer.vue'
import CollectorAlert from './CollectorAlert.vue'

const props = defineProps<{ id: number }>()
const store = usePortalStore()
const session = useSessionStore()

const detail = ref<CaseDetail | null>(null)
const state = ref<'loading' | 'ready' | 'error'>('loading')
const loadError = ref('')

type DrawerName = 'edit' | 'team' | 'contacts' | 'close' | 'hours'
const drawer = ref<DrawerName | null>(null)

async function load(): Promise<void> {
  state.value = detail.value ? 'ready' : 'loading'
  try {
    detail.value = await casesApi.get(props.id)
    state.value = 'ready'
  } catch (error) {
    loadError.value = errorMessage(error)
    state.value = 'error'
  }
}

onMounted(load)

// Changes made elsewhere (e.g. advancing from a table) bump lastActivityAt: refresh.
watch(
  () => store.findIncident(props.id)?.lastActivityAt,
  (next, previous) => {
    if (previous && next && next !== detail.value?.lastActivityAt) void load()
  },
)

const canEdit = computed(() => canEditCase(session.user, detail.value))
const canManage = computed(() => session.can('lead'))
const canLogHours = computed(() => session.can('analyst'))

function applied(updated: CaseDetail | undefined): void {
  if (updated) detail.value = updated
  drawer.value = null
}

async function afterHoursLogged(): Promise<void> {
  drawer.value = null
  await load()
  store.remember(detail.value!)
}
</script>

<template>
  <LoadingSkeleton v-if="state === 'loading'" :rows="4" />
  <div v-else-if="state === 'error' || !detail" class="case-error" role="alert">
    <EmptyState :icon="CircleAlert" title="This case could not be loaded" :description="loadError">
      <BaseButton @click="load">Retry</BaseButton>
    </EmptyState>
  </div>
  <div v-else class="case">
    <CollectorAlert v-for="collector in store.unreachableCollectors" :key="collector.id" :collector="collector" />
    <CaseSummary :incident="detail" :can-edit="canEdit" @changed="applied" />

    <div class="case__columns">
      <div class="case__side">
        <CaseActionsPanel
          :can-edit="canEdit"
          :can-log-hours="canLogHours"
          :closed="detail.status === 'cleaning' || detail.status === 'billing'"
          @edit="drawer = 'edit'"
          @log-hours="drawer = 'hours'"
          @close-case="drawer = 'close'"
        />
        <CaseTeamPanel
          :incident="detail"
          :can-manage="canManage"
          @edit-team="drawer = 'team'"
          @edit-contacts="drawer = 'contacts'"
        />
      </div>

      <div class="case__main">
        <div class="case__charts">
          <HoursPanel :incident="detail" class="case__hours" />
          <TimelinePanel :incident="detail" class="case__timeline" />
        </div>
        <ProcessSteps :incident="detail" />
        <ActivityLog :entries="detail.activity" />
      </div>
    </div>

    <CaseFormDrawer :open="drawer === 'edit'" :incident="detail" @close="drawer = null" @saved="applied" />
    <CaseTeamDrawer :open="drawer === 'team'" :incident="detail" @close="drawer = null" @saved="applied" />
    <CaseContactsDrawer :open="drawer === 'contacts'" :incident="detail" @close="drawer = null" @saved="applied" />
    <CloseCaseDrawer :open="drawer === 'close'" :incident="detail" @close="drawer = null" @saved="applied" />
    <TimeEntryDrawer :open="drawer === 'hours'" :case-id="detail.id" @close="drawer = null" @saved="afterHoursLogged" />
  </div>
</template>

<style scoped>
.case {
  display: flex;
  flex-direction: column;
  gap: 18px;
  animation: fade-in 250ms var(--ease-out);
}

.case-error {
  background: var(--c-surface);
  border: 1px solid var(--c-line);
  border-radius: var(--radius-card);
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
</style>
