<script setup lang="ts">
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { usePortalStore } from '@/stores/portal'
import { useSessionStore } from '@/stores/session'
import { formatHours } from '@/domain/format'
import { budgetPercent } from '@/domain/incident'
import PanelCard from '@/components/ui/PanelCard.vue'
import StatusFilterChips from '@/components/ui/StatusFilterChips.vue'
import KpiStrip, { type Kpi } from '@/components/overview/KpiStrip.vue'
import WeeklyLoadChart from '@/components/overview/WeeklyLoadChart.vue'
import ClosedIncidentsTable from '@/components/overview/ClosedIncidentsTable.vue'
import IncidentTable from '@/components/incidents/IncidentTable.vue'
import RotationList from '@/components/team/RotationList.vue'

const store = usePortalStore()
const session = useSessionStore()
const { activeIncidents, filteredIncidents, overview, hoursTotals } = storeToRefs(store)

const kpis = computed<Kpi[]>(() => {
  const figures = overview.value?.kpis
  const { used, budget } = hoursTotals.value
  return [
    {
      label: 'Active incidents',
      value: String(figures?.activeCases ?? activeIncidents.value.length),
      hint: `${figures?.p1Cases ?? 0} of them P1`,
    },
    {
      label: 'Hours this week',
      value: formatHours(figures?.weightedHoursThisWeek ?? 0),
      hint: 'weighted, since Monday',
    },
    {
      label: 'Available today',
      value: `${figures?.availableToday ?? 0}/${figures?.teamSize ?? 0}`,
      hint: 'analysts on Incident in the planning',
    },
    {
      label: 'Budget consumed',
      value: formatHours(used),
      delta: budget > 0 ? `${budgetPercent(used, budget)}%` : undefined,
      deltaTone: 'info',
      hint: budget > 0 ? `of ${formatHours(budget)} on active incidents` : 'no budget set on active incidents',
    },
  ]
})

const weeks = computed(() =>
  (overview.value?.weeklyHours ?? []).map((week) => ({
    label: week.weekStart.slice(8, 10) + '/' + week.weekStart.slice(5, 7),
    hours: week.hoursWeighted,
  })),
)
</script>

<template>
  <div class="overview">
    <KpiStrip :kpis="kpis" />

    <div class="overview__split">
      <PanelCard title="Ongoing incidents" flush class="overview__incidents">
        <template #badge>
          <span class="count-pill mono">{{ activeIncidents.length }} active</span>
        </template>
        <template #actions>
          <StatusFilterChips />
        </template>
        <IncidentTable
          :incidents="filteredIncidents"
          :can-advance="session.can('lead')"
          caption="Ongoing incidents"
          @reset-filters="store.resetFilters()"
        />
      </PanelCard>

      <div class="overview__side">
        <PanelCard title="This week" description="Rotation from the planning">
          <RotationList :slots="overview?.rotation ?? []" />
        </PanelCard>
        <PanelCard title="Weekly load" description="Weighted hours logged per week">
          <WeeklyLoadChart :weeks="weeks" />
        </PanelCard>
      </div>
    </div>

    <PanelCard title="Recently closed" meta="billing" flush>
      <ClosedIncidentsTable :incidents="overview?.closedCases ?? []" />
    </PanelCard>
  </div>
</template>

<style scoped>
.overview {
  display: flex;
  flex-direction: column;
  gap: 22px;
  animation: fade-in 250ms var(--ease-out);
}

.overview__split {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 18px;
}

.overview__incidents {
  flex: 2.6 1 640px;
}

.overview__side {
  flex: 1 1 280px;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.count-pill {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  background: var(--c-blue-50);
  color: var(--c-ink-muted);
}



</style>
