<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { usePortalStore } from '@/stores/portal'
import { useSessionStore } from '@/stores/session'
import PanelCard from '@/components/ui/PanelCard.vue'
import StatusFilterChips from '@/components/ui/StatusFilterChips.vue'
import IncidentTable from '@/components/incidents/IncidentTable.vue'

const store = usePortalStore()
const session = useSessionStore()
const { filteredIncidents } = storeToRefs(store)
</script>

<template>
  <div class="incidents">
    <div class="incidents__toolbar">
      <StatusFilterChips show-counts size="md" />
      <p class="incidents__count" aria-live="polite">
        {{ filteredIncidents.length }} {{ filteredIncidents.length === 1 ? 'result' : 'results' }} · sorted by latest
        activity
      </p>
    </div>
    <PanelCard flush>
      <IncidentTable
        :incidents="filteredIncidents"
        :can-advance="session.can('lead')"
        caption="All incidents"
        @reset-filters="store.resetFilters()"
      />
    </PanelCard>
  </div>
</template>

<style scoped>
.incidents {
  display: flex;
  flex-direction: column;
  gap: 16px;
  animation: fade-in 250ms var(--ease-out);
}

.incidents__toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.incidents__count {
  margin: 0 0 0 auto;
  font-size: 12.5px;
  color: var(--c-ink-subtle);
}
</style>
