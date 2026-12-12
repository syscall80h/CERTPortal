<script setup lang="ts">
import type { ClosedIncident } from '@/types/portal'
import { formatHours } from '@/domain/format'
import SoftTag from '@/components/ui/SoftTag.vue'

defineProps<{ incidents: ClosedIncident[] }>()
</script>

<template>
  <table class="data-table closed">
    <caption class="visually-hidden">Top closed incidents</caption>
    <colgroup>
      <col style="width: 30%" />
      <col style="width: 14%" />
      <col style="width: 20%" />
      <col style="width: 18%" />
      <col style="width: 18%" />
    </colgroup>
    <thead>
      <tr>
        <th scope="col">Case</th>
        <th scope="col">Time</th>
        <th scope="col">Type</th>
        <th scope="col">Lead</th>
        <th scope="col">Report</th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="incident in incidents" :key="incident.id">
        <td>
          <span class="case__id mono">{{ incident.id }}</span>
          <div class="case__name">{{ incident.codename }}</div>
        </td>
        <td class="mono">{{ formatHours(incident.hoursSpent) }}</td>
        <td>{{ incident.type }}</td>
        <td>{{ incident.lead }}</td>
        <td><SoftTag tone="success">{{ incident.report }}</SoftTag></td>
      </tr>
    </tbody>
  </table>
</template>

<style scoped>
.closed {
  min-width: 760px;
}

.case__id {
  font-size: 12px;
  color: var(--c-ink-subtle);
}

.case__name {
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
