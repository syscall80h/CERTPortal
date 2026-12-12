<script setup lang="ts">
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { usePortalStore } from '@/stores/portal'
import { formatHours } from '@/domain/format'
import PanelCard from '@/components/ui/PanelCard.vue'
import StatusFilterChips from '@/components/ui/StatusFilterChips.vue'
import KpiStrip, { type Kpi } from '@/components/overview/KpiStrip.vue'
import WeeklyLoadChart from '@/components/overview/WeeklyLoadChart.vue'
import ClosedIncidentsTable from '@/components/overview/ClosedIncidentsTable.vue'
import IncidentTable from '@/components/incidents/IncidentTable.vue'
import TeamRoster from '@/components/team/TeamRoster.vue'

const store = usePortalStore()
const { activeIncidents, filteredIncidents, team, weeklyLoad, closedIncidents, records, hoursTotals } = storeToRefs(store)

const kpis = computed<Kpi[]>(() => {
  const active = activeIncidents.value
  const p1Count = active.filter((incident) => incident.priority === 'P1').length
  const { used, budget } = hoursTotals.value
  const streak = records.value
  return [
    {
      label: 'Ongoing incidents',
      value: String(active.length),
      delta: streak ? `+${streak.ongoingDelta}` : undefined,
      deltaTone: 'warn',
      hint: `${p1Count} of them P1`,
    },
    { label: 'Streak', value: `${streak?.streakDays ?? 0} d`, hint: 'without an SLA breach' },
    { label: 'Record', value: `${streak?.recordDays ?? 0} d`, hint: `best run · ${streak?.recordPeriod ?? ''}` },
    {
      label: 'Hours consumed',
      value: formatHours(used),
      delta: `${Math.round((used / budget) * 100)}%`,
      deltaTone: 'info',
      hint: `of ${formatHours(budget)} contracted`,
    },
  ]
})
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
          can-advance
          caption="Ongoing incidents"
          @reset-filters="store.resetFilters()"
        />
      </PanelCard>

      <div class="overview__side">
        <PanelCard title="Team" :meta="records ? `week ${records.week}` : undefined">
          <TeamRoster :members="team" />
          <RouterLink to="/team" class="roster-link">View the on-call schedule</RouterLink>
        </PanelCard>

        <PanelCard title="Weekly load" description="Hours consumed vs contracted">
          <WeeklyLoadChart :weeks="weeklyLoad" />
        </PanelCard>
      </div>
    </div>

    <PanelCard title="Top 10 closed incidents" meta="last 30 days" flush>
      <template #actions>
        <RouterLink to="/reports" class="panel-link">Export summary</RouterLink>
      </template>
      <ClosedIncidentsTable :incidents="closedIncidents" />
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

.roster-link {
  display: block;
  margin-top: 12px;
  padding: 8px;
  border: 1px solid var(--c-line);
  border-radius: 8px;
  background: var(--c-surface-sunken);
  font-size: 12.5px;
  font-weight: 600;
  text-align: center;
  color: var(--c-ink);
  transition:
    background-color 150ms var(--ease-out),
    border-color 150ms var(--ease-out);
}

.roster-link:hover {
  background: var(--c-blue-50);
  border-color: var(--c-blue-300);
  color: var(--c-ink);
  text-decoration: none;
}

.panel-link {
  font-size: 12.5px;
  font-weight: 600;
}
</style>
