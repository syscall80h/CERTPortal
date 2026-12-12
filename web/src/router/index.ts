import { createRouter, createWebHistory } from 'vue-router'
import type { Role } from '@/types/portal'
import { useSessionStore } from '@/stores/session'

export type Section = 'overview' | 'incidents' | 'hours' | 'planning' | 'team' | 'clients' | 'admin'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    crumb?: string
    section?: Section
    /** Reachable without a session. */
    public?: boolean
    /** Lowest role allowed to open the page. */
    minRole?: Role
  }
}

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { public: true },
    },
    {
      path: '/',
      name: 'overview',
      component: () => import('@/views/OverviewView.vue'),
      meta: { title: 'Overview', crumb: 'CERTPortal / Overview', section: 'overview' },
    },
    {
      path: '/incidents',
      name: 'incidents',
      component: () => import('@/views/IncidentsView.vue'),
      meta: { title: 'Incidents', crumb: 'CERTPortal / Incidents', section: 'incidents' },
    },
    {
      path: '/incidents/import',
      name: 'import',
      component: () => import('@/views/ImportView.vue'),
      meta: { title: 'Import from RTIR / DFIR-IRIS', crumb: 'CERTPortal / Incidents', section: 'incidents', minRole: 'analyst' },
    },
    {
      path: '/incidents/:id(\\d+)',
      name: 'incident',
      component: () => import('@/views/IncidentDetailView.vue'),
      props: (route) => ({ id: Number(route.params.id) }),
      meta: { section: 'incidents' },
    },
    {
      path: '/hours',
      name: 'hours',
      component: () => import('@/views/HoursView.vue'),
      meta: { title: 'My hours', crumb: 'CERTPortal / Operations', section: 'hours', minRole: 'analyst' },
    },
    {
      path: '/planning',
      name: 'planning',
      component: () => import('@/views/PlanningView.vue'),
      meta: { title: 'Planning', crumb: 'CERTPortal / Organization', section: 'planning' },
    },
    {
      path: '/team',
      name: 'team',
      component: () => import('@/views/TeamView.vue'),
      meta: { title: 'Team', crumb: 'CERTPortal / Organization', section: 'team' },
    },
    {
      path: '/clients',
      name: 'clients',
      component: () => import('@/views/ClientsView.vue'),
      meta: { title: 'Clients & contacts', crumb: 'CERTPortal / Organization', section: 'clients' },
    },
    {
      path: '/admin',
      name: 'admin',
      component: () => import('@/views/AdminView.vue'),
      meta: { title: 'Admin', crumb: 'CERTPortal / Organization', section: 'admin', minRole: 'admin' },
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to) => {
  const session = useSessionStore()
  if (session.state === 'unknown') {
    try {
      await session.restore()
    } catch {
      // API unreachable: let the shell show its error state rather than bouncing to login.
      return to.meta.public ? true : undefined
    }
  }
  if (to.meta.public) return session.state === 'signed-in' ? { path: '/' } : true
  if (session.state !== 'signed-in') {
    return { name: 'login', query: to.fullPath === '/' ? {} : { next: to.fullPath } }
  }
  if (to.meta.minRole && !session.can(to.meta.minRole)) return { path: '/' }
  return true
})
