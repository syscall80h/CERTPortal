<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { usePortalStore } from '@/stores/portal'
import { useActionDrawer } from '@/composables/useActionDrawer'
import { getPortalService } from '@/services/portalService'
import PanelCard from '@/components/ui/PanelCard.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import DocumentsTable from '@/components/reports/DocumentsTable.vue'

const { documents } = storeToRefs(usePortalStore())
const drawer = useActionDrawer()

function openReportGenerator(): void {
  drawer.open({
    title: 'Generate report',
    body: 'The report is built from validated artefacts, then added to the library.',
    fields: [
      { label: 'Type', value: 'Interim report', hint: 'PDF' },
      { label: 'Case', value: '— to select', hint: 'ongoing cases' },
      { label: 'Distribution', value: 'Client + PM', hint: 'SFTP' },
    ],
    submitLabel: 'Generate',
    loadingLabel: 'Building the report…',
    doneTitle: 'Report generated',
    doneBody: 'The report was added to the library, awaiting review.',
    toast: 'Report generated',
    run: () => getPortalService().runAction('generate-report'),
  })
}
</script>

<template>
  <PanelCard title="Report library" flush class="reports">
    <template #actions>
      <BaseButton variant="primary" size="sm" @click="openReportGenerator">Generate</BaseButton>
    </template>
    <DocumentsTable :documents="documents" show-case caption="Report library" />
  </PanelCard>
</template>

<style scoped>
.reports {
  animation: fade-in 250ms var(--ease-out);
}
</style>
