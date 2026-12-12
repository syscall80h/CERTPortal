<script setup lang="ts">
import { Archive } from 'lucide-vue-next'
import type { Incident } from '@/types/portal'
import { formatDate, formatHours } from '@/domain/format'
import EmptyState from '@/components/ui/EmptyState.vue'

defineProps<{ incidents: Incident[] }>()
</script>

<template>
  <div class="table-scroll">
    <table v-if="incidents.length" class="data-table closed">
      <caption class="visually-hidden">Recently closed incidents</caption>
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
          <th scope="col">Weighted hours</th>
          <th scope="col">Type</th>
          <th scope="col">Lead</th>
          <th scope="col">Closed</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="incident in incidents" :key="incident.id">
          <td>
            <span class="case__id mono">{{ incident.reference }}</span>
            <RouterLink :to="{ name: 'incident', params: { id: incident.id } }" class="case__name">{{ incident.codename }}</RouterLink>
          </td>
          <td class="mono">{{ formatHours(incident.hoursWeighted) }}</td>
          <td>{{ incident.incidentType }}</td>
          <td>{{ incident.lead?.name ?? '—' }}</td>
          <td class="mono">{{ incident.closedAt ? formatDate(incident.closedAt) : '—' }}</td>
        </tr>
      </tbody>
    </table>
    <EmptyState v-else :icon="Archive" title="No closed incident yet" description="Cases set to Billing appear here." />
  </div>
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
  display: block;
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
