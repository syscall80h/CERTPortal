<script setup lang="ts">
import { computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { CircleAlert, TriangleAlert } from 'lucide-vue-next'
import { usePortalStore } from '@/stores/portal'
import { useSessionStore } from '@/stores/session'
import { setUnauthorizedHandler } from '@/services/http'
import AppSidebar from '@/components/layout/AppSidebar.vue'
import AppHeader from '@/components/layout/AppHeader.vue'
import ToastNotice from '@/components/ui/ToastNotice.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import LoadingSkeleton from '@/components/ui/LoadingSkeleton.vue'

const route = useRoute()
const router = useRouter()
const store = usePortalStore()
const session = useSessionStore()
const { loadState, loadError } = storeToRefs(store)
const { state: sessionState, isBreakGlass } = storeToRefs(session)

onMounted(() => {
  setUnauthorizedHandler(() => {
    session.expire()
    void router.push({ name: 'login', query: { next: route.fullPath } })
  })
})

// Load portal data once signed in; drop it when signed out.
watch(
  sessionState,
  (state) => {
    if (state === 'signed-in' && loadState.value === 'idle') void store.load()
    if (state === 'signed-out') store.clear()
  },
  { immediate: true },
)

const isPublic = computed(() => route.meta.public === true)

const currentIncident = computed(() =>
  route.name === 'incident' ? store.findIncident(Number(route.params.id)) : undefined,
)

const title = computed(() => {
  if (route.name === 'incident') return currentIncident.value?.codename ?? 'Incident'
  return route.meta.title ?? ''
})

const crumb = computed(() => {
  const incident = currentIncident.value
  if (route.name === 'incident') {
    return incident ? `CERTPortal / Incidents / ${incident.reference}` : 'CERTPortal / Incidents'
  }
  return route.meta.crumb ?? 'CERTPortal'
})
</script>

<template>
  <RouterView v-if="isPublic" />
  <div v-else class="shell">
    <AppSidebar />
    <main class="main">
      <div v-if="isBreakGlass" class="break-glass" role="status">
        <TriangleAlert :size="16" aria-hidden="true" />
        <span><strong>Break-glass session.</strong> Every action is logged. Sign out as soon as the directory is back.</span>
      </div>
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

.break-glass {
  position: sticky;
  top: 0;
  z-index: 30;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 28px;
  line-height: 1.4;
  background: var(--c-danger);
  color: #fff;
  font-size: 13px;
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
