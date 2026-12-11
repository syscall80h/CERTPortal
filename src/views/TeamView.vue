<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { usePortalStore } from '@/stores/portal'
import PanelCard from '@/components/ui/PanelCard.vue'
import TeamRoster from '@/components/team/TeamRoster.vue'

const { team, records } = storeToRefs(usePortalStore())
</script>

<template>
  <div class="team">
    <PanelCard :title="records ? `Week ${records.week} rotation` : 'Rotation'">
      <TeamRoster :members="team" size="comfortable" />
    </PanelCard>

    <PanelCard title="Team consistency">
      <div v-if="records" class="records">
        <div class="record">
          <p class="record__label">Streak</p>
          <p class="record__value mono">{{ records.streakDays }} d</p>
          <p class="record__hint">days without an SLA breach</p>
        </div>
        <div class="record">
          <p class="record__label">Record</p>
          <p class="record__value mono">{{ records.recordDays }} d</p>
          <p class="record__hint">best run ({{ records.recordPeriod }})</p>
        </div>
      </div>
      <p class="team__note">
        On-call and triage rotate every Monday at 09:00. The coordinator validates the workload before the handover.
      </p>
    </PanelCard>
  </div>
</template>

<style scoped>
.team {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  align-items: start;
  gap: 18px;
  animation: fade-in 250ms var(--ease-out);
}

.records {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin-top: 2px;
}

.record {
  padding: 14px;
  border: 1px solid var(--c-line);
  border-radius: 10px;
}

.record p {
  margin: 0;
}

.record__label {
  font-size: 11.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: var(--c-ink-subtle);
}

.record__value {
  margin-top: 8px !important;
  font-size: 28px;
  font-weight: 600;
  line-height: 1.25;
}

.record__hint {
  font-size: 12px;
  color: var(--c-ink-subtle);
}

.team__note {
  margin: 16px 0 0;
  font-size: 12.5px;
  color: var(--c-ink-muted);
}
</style>
