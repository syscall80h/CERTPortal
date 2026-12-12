<script setup lang="ts">
import { computed } from 'vue'
import { SearchX } from 'lucide-vue-next'
import { usePortalStore } from '@/stores/portal'
import EmptyState from '@/components/ui/EmptyState.vue'
import CaseDetail from '@/components/case/CaseDetail.vue'

const props = defineProps<{ id: string }>()

const store = usePortalStore()
const incident = computed(() => store.findIncident(props.id))
</script>

<template>
  <CaseDetail v-if="incident" :key="incident.id" :incident="incident" />
  <div v-else class="not-found">
    <EmptyState :icon="SearchX" :title="`No incident ${id}`" description="It may have been archived, or the link is wrong.">
      <RouterLink to="/incidents">Back to incidents</RouterLink>
    </EmptyState>
  </div>
</template>

<style scoped>
.not-found {
  background: var(--c-surface);
  border: 1px solid var(--c-line);
  border-radius: var(--radius-card);
}
</style>
