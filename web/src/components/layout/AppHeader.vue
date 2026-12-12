<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { Plus, Search } from 'lucide-vue-next'
import type { CaseDetail } from '@/types/portal'
import { usePortalStore } from '@/stores/portal'
import { useSessionStore } from '@/stores/session'
import BaseButton from '@/components/ui/BaseButton.vue'
import CaseFormDrawer from '@/components/case/CaseFormDrawer.vue'

defineProps<{ title: string; crumb: string }>()

const route = useRoute()
const router = useRouter()
const { query } = storeToRefs(usePortalStore())
const session = useSessionStore()
const creating = ref(false)
const searchInput = ref<HTMLInputElement | null>(null)

/** Search filters incident lists; from any other page, typing jumps to the incident list. */
function onSearchInput(): void {
  if (route.name !== 'overview' && route.name !== 'incidents') {
    router.push({ name: 'incidents' })
  }
}

function onGlobalKeydown(event: KeyboardEvent): void {
  if (event.key !== '/' || event.ctrlKey || event.metaKey || event.altKey) return
  const target = event.target as HTMLElement | null
  if (target && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName))) return
  event.preventDefault()
  searchInput.value?.focus()
}

onMounted(() => document.addEventListener('keydown', onGlobalKeydown))
onBeforeUnmount(() => document.removeEventListener('keydown', onGlobalKeydown))

function onCreated(detail: CaseDetail): void {
  creating.value = false
  void router.push({ name: 'incident', params: { id: detail.id } })
}
</script>

<template>
  <header class="header">
    <div class="header__titles">
      <p class="header__crumb mono">{{ crumb }}</p>
      <h1 class="header__title">{{ title }}</h1>
    </div>
    <div class="header__tools">
      <div class="search">
        <Search class="search__icon" :size="14" aria-hidden="true" />
        <label for="global-search" class="visually-hidden">Search incidents</label>
        <input
          id="global-search"
          ref="searchInput"
          v-model="query"
          type="search"
          class="search__input"
          placeholder="Search case, codename, client…"
          autocomplete="off"
          @input="onSearchInput"
        />
        <kbd class="search__key mono" aria-hidden="true">/</kbd>
      </div>
      <BaseButton v-if="session.can('analyst')" variant="primary" @click="creating = true">
        <Plus :size="15" :stroke-width="2.25" aria-hidden="true" />New incident
      </BaseButton>
    </div>
    <CaseFormDrawer :open="creating" @close="creating = false" @saved="onCreated" />
  </header>
</template>

<style scoped>
.header {
  position: sticky;
  top: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 18px;
  padding: 14px 28px;
  background: var(--c-header);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--c-line);
}

.header__titles {
  flex: 1;
  min-width: 0;
}

.header__crumb {
  margin: 0;
  font-size: 11px;
  letter-spacing: 0.02em;
  color: var(--c-ink-subtle);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.header__title {
  margin-top: 2px;
  font-size: 19px;
  letter-spacing: -0.02em;
}

.header__tools {
  display: flex;
  align-items: center;
  gap: 9px;
}

.search {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 270px;
  max-width: 44vw;
  padding: 7px 8px 7px 11px;
  border: 1px solid var(--c-line);
  border-radius: var(--radius);
  background: var(--c-surface);
  transition: border-color 150ms var(--ease-out);
}

.search:focus-within {
  border-color: var(--c-blue);
  box-shadow: 0 0 0 3px var(--c-blue-100);
}

.search__icon {
  flex: 0 0 14px;
  color: var(--c-ink-subtle);
}

.search__input {
  width: 100%;
  min-width: 0;
  border: none;
  outline: none;
  background: transparent;
  font-size: 13px;
}

.search__input::placeholder {
  color: var(--c-ink-subtle);
}

.search__key {
  flex: 0 0 auto;
  padding: 0 6px;
  border: 1px solid var(--c-line);
  border-radius: 5px;
  font-size: 11px;
  color: var(--c-ink-subtle);
  background: var(--c-surface-sunken);
}

@media (max-width: 640px) {
  .header {
    padding: 12px 16px;
  }

  .header__tools {
    width: 100%;
  }

  .search {
    flex: 1;
    max-width: none;
  }
}
</style>
