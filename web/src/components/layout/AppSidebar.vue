<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, type Component } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { Building2, CalendarDays, Clock, LayoutDashboard, LogOut, Settings, ShieldAlert, Users } from 'lucide-vue-next'
import type { CollectorStatus } from '@/types/portal'
import { formatRelative } from '@/domain/format'
import { useNow } from '@/composables/useNow'
import type { Section } from '@/router'
import { usePortalStore } from '@/stores/portal'
import { ROLE_LABELS, useSessionStore } from '@/stores/session'
import PersonAvatar from '@/components/ui/PersonAvatar.vue'

interface NavItem {
  to: string
  label: string
  icon: Component
  section: Section
  count?: number
}

const route = useRoute()
const router = useRouter()
const store = usePortalStore()
const session = useSessionStore()
const { activeIncidents, integrations, loadState } = storeToRefs(store)
const { user } = storeToRefs(session)

const operations = computed<NavItem[]>(() => [
  { to: '/', label: 'Overview', icon: LayoutDashboard, section: 'overview' },
  {
    to: '/incidents',
    label: 'Incidents',
    icon: ShieldAlert,
    section: 'incidents',
    count: loadState.value === 'ready' ? activeIncidents.value.length : undefined,
  },
  ...(session.can('analyst') ? [{ to: '/hours', label: 'My hours', icon: Clock, section: 'hours' as const }] : []),
])

const organization = computed<NavItem[]>(() => [
  { to: '/planning', label: 'Planning', icon: CalendarDays, section: 'planning' },
  { to: '/team', label: 'Team', icon: Users, section: 'team' },
  { to: '/clients', label: 'Clients & contacts', icon: Building2, section: 'clients' },
  ...(session.can('admin') ? [{ to: '/admin', label: 'Admin', icon: Settings, section: 'admin' as const }] : []),
])

const now = useNow()
// The worker refreshes the status every few minutes; follow it while the page stays open.
let refresh: ReturnType<typeof setInterval> | undefined
onMounted(() => (refresh = setInterval(() => void store.refreshIntegrations().catch(() => undefined), 60_000)))
onBeforeUnmount(() => clearInterval(refresh))

function collectorState(collector: CollectorStatus): 'online' | 'offline' | 'unknown' {
  if (collector.reachable === null) return 'unknown'
  return collector.reachable ? 'online' : 'offline'
}

function collectorLine(collector: CollectorStatus): string {
  if (collector.reachable === null) return 'not synchronised yet'
  if (!collector.reachable) {
    return collector.checkedAt ? `unreachable · ${formatRelative(collector.checkedAt, now.value)}` : 'unreachable'
  }
  return `${collector.clientsOnline ?? 0}/${collector.clientsTotal ?? 0} clients online`
}

function isCurrent(item: NavItem): boolean {
  return route.meta.section === item.section
}

async function signOut(): Promise<void> {
  await session.logout().catch(() => undefined)
  await router.push({ name: 'login' })
}
</script>

<template>
  <aside class="sidebar">
    <RouterLink to="/" class="brand" aria-label="CERTPortal home">
      <span class="brand__mark mono" aria-hidden="true">DF</span>
      <span class="brand__text">
        <span class="brand__name">CERTPortal</span>
        <span class="brand__env mono">DFIR operations</span>
      </span>
    </RouterLink>

    <nav class="nav" aria-label="Main">
      <h2 class="nav__group">Operations</h2>
      <RouterLink
        v-for="item in operations"
        :key="item.label"
        :to="item.to"
        class="nav__item"
        :class="{ 'nav__item--current': isCurrent(item) }"
        :aria-current="isCurrent(item) ? 'page' : undefined"
        :title="item.label"
      >
        <component :is="item.icon" class="nav__icon" :size="16" :stroke-width="1.75" aria-hidden="true" />
        <span class="nav__label">{{ item.label }}</span>
        <span v-if="item.count" class="nav__count mono" :aria-label="`${item.count} active`">{{ item.count }}</span>
      </RouterLink>

      <h2 class="nav__group nav__group--spaced">Organization</h2>
      <RouterLink
        v-for="item in organization"
        :key="item.label"
        :to="item.to"
        class="nav__item"
        :class="{ 'nav__item--current': isCurrent(item) }"
        :aria-current="isCurrent(item) ? 'page' : undefined"
        :title="item.label"
      >
        <component :is="item.icon" class="nav__icon" :size="16" :stroke-width="1.75" aria-hidden="true" />
        <span class="nav__label">{{ item.label }}</span>
      </RouterLink>
    </nav>

    <div class="sidebar__footer">
      <div
        v-for="collector in integrations.collectors"
        :key="collector.id"
        class="collector"
        :title="collector.error || (collector.version ? `Velociraptor ${collector.version}` : collector.name)"
      >
        <p class="collector__name">
          <span
            class="collector__dot"
            :class="`collector__dot--${collectorState(collector)}`"
            aria-hidden="true"
          />
          <span class="collector__label">{{ collector.name }}</span>
          <span class="visually-hidden">{{ collectorState(collector) }}</span>
        </p>
        <p class="collector__seen mono">{{ collectorLine(collector) }}</p>
      </div>
      <div v-if="user" class="user">
        <PersonAvatar :name="user.displayName" :size="30" :accent="user.isBreakGlass ? 'red' : 'blue'" />
        <div class="user__text">
          <p class="user__name">{{ user.displayName }}</p>
          <p class="user__role">{{ ROLE_LABELS[user.role] }}</p>
        </div>
        <button type="button" class="user__signout" aria-label="Sign out" title="Sign out" @click="signOut">
          <LogOut :size="15" aria-hidden="true" />
        </button>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  width: var(--sidebar-width);
  flex: 0 0 var(--sidebar-width);
  display: flex;
  flex-direction: column;
  background: var(--c-side-bg);
  color: var(--c-side-text);
}

.brand {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 22px 20px 18px;
  border-bottom: 1px solid var(--c-side-line);
  color: inherit;
}

.brand:hover {
  color: inherit;
  text-decoration: none;
}

.brand__mark {
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  border-radius: 8px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  color: var(--c-navy);
  font-weight: 600;
  font-size: 13px;
}

.brand__text {
  display: flex;
  flex-direction: column;
}

.brand__name {
  font-weight: 600;
  font-size: 14.5px;
  letter-spacing: -0.01em;
}

.brand__env {
  font-size: 11px;
  color: var(--c-side-muted);
}

.nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 14px 12px;
}

.nav__group {
  padding: 8px 10px 6px;
  font-size: 10.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.09em;
  color: var(--c-side-label);
}

.nav__group--spaced {
  padding-top: 16px;
}

.nav__item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  border-radius: 8px;
  font-size: 13.5px;
  font-weight: 500;
  color: var(--c-side-muted);
  transition: background-color 150ms var(--ease-out);
}

.nav__item:hover {
  background: var(--c-side-hover);
  color: var(--c-side-text);
  text-decoration: none;
}

.nav__item--current,
.nav__item--current:hover {
  background: var(--c-side-active);
  color: #fff;
}

.nav__item:focus-visible {
  outline-color: #fff;
}

.nav__icon {
  flex: 0 0 16px;
  opacity: 0.85;
}

.nav__label {
  flex: 1;
}

.nav__count {
  font-size: 11px;
  padding: 1px 7px;
  border-radius: var(--radius-pill);
  background: var(--c-side-pill);
  color: var(--c-side-text);
}

.sidebar__footer {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 14px;
  border-top: 1px solid var(--c-side-line);
}

.collector {
  padding: 12px;
  border-radius: 10px;
  background: var(--c-side-card);
}

.collector__name,
.collector__seen,
.user__name,
.user__role {
  margin: 0;
}

.collector__name {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 11.5px;
  font-weight: 500;
  color: var(--c-side-muted);
}

.collector__dot {
  width: 7px;
  height: 7px;
  flex: 0 0 7px;
  border-radius: 50%;
  background: oklch(0.72 0.15 150);
}

.collector__dot--unknown {
  background: var(--c-side-label);
}

.collector__dot--offline {
  background: oklch(0.68 0.17 25);
  animation: pulse 2s infinite;
}

.collector__seen {
  margin-top: 5px;
  font-size: 11px;
  color: var(--c-side-label);
}

.user {
  display: flex;
  align-items: center;
  gap: 10px;
}

.user__text {
  flex: 1;
  min-width: 0;
}

.user__signout {
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--c-side-line);
  border-radius: 8px;
  background: none;
  color: var(--c-side-muted);
}

.user__signout:hover {
  background: var(--c-side-hover);
  color: var(--c-side-text);
}

.user__name {
  font-size: 12.5px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.user__role {
  font-size: 11px;
  color: var(--c-side-muted);
}

/* Narrow screens: collapse to an icon rail. */
@media (max-width: 960px) {
  .sidebar {
    width: 64px;
    flex-basis: 64px;
  }

  .brand {
    justify-content: center;
    padding: 18px 0;
  }

  .brand__text,
  .nav__label,
  .nav__count,
  .nav__group,
  .collector,
  .user__text {
    display: none;
  }

  .nav {
    padding: 14px 10px;
    gap: 4px;
  }

  .nav__item {
    justify-content: center;
    padding: 10px 0;
  }

  .sidebar__footer {
    align-items: center;
    padding: 14px 0;
  }

  .user {
    flex-direction: column;
  }
}
</style>
