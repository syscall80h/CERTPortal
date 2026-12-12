<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { storeToRefs } from 'pinia'
import { CircleAlert } from 'lucide-vue-next'
import { usePortalStore } from '@/stores/portal'
import AppSidebar from '@/components/layout/AppSidebar.vue'
import AppHeader from '@/components/layout/AppHeader.vue'
import ActionDrawer from '@/components/ui/ActionDrawer.vue'
import ToastNotice from '@/components/ui/ToastNotice.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import LoadingSkeleton from '@/components/ui/LoadingSkeleton.vue'

const route = useRoute()
const store = usePortalStore()
const { loadState, loadError } = storeToRefs(store)

onMounted(() => store.load())

const currentIncident = computed(() =>
  route.name === 'incident' ? store.findIncident(String(route.params.id)) : undefined,
)

const title = computed(() => {
  if (route.name === 'incident') return currentIncident.value?.codename ?? String(route.params.id)
  return route.meta.title ?? ''
})

const crumb = computed(() => {
  const incident = currentIncident.value
  if (route.name === 'incident') {
    return incident
      ? `DFIR Portal / Incidents / ${incident.id} · ${incident.sources.join(' · ')}`
      : 'DFIR Portal / Incidents'
  }
  return route.meta.crumb ?? 'DFIR Portal'
})
</script>

<template>
  <div class="shell">
    <AppSidebar />
    <main class="main">
      <AppHeader :title="title" :crumb="crumb" />
      <div class="content">
        <LoadingSkeleton v-if="loadState === 'idle' || loadState === 'loading'" />
        <div v-else-if="loadState === 'error'" class="load-error" role="alert">
          <EmptyState
            :icon="CircleAlert"
            title="The portal data could not be loaded"
            :description="loadError ? `${loadError}. Check your connection, then retry.` : 'Check your connection, then retry.'"
          >
            <BaseButton @click="store.load()">Retry</BaseButton>
          </EmptyState>
        </div>
        <RouterView v-else />
      </div>
    </main>
    <ActionDrawer />
    <ToastNotice />
  </div>
</template>

<style scoped>
.shell {
  display: flex;
  min-height: 100vh;
}

.main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.content {
  padding: 26px 28px 56px;
}

.load-error {
  background: var(--c-surface);
  border: 1px solid var(--c-line);
  border-radius: var(--radius-card);
}

@media (max-width: 640px) {
  .content {
    padding: 18px 16px 48px;
  }
}
</style>
