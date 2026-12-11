import { createRouter, createWebHistory } from 'vue-router'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    crumb?: string
    section?: 'overview' | 'incidents' | 'reports' | 'team'
  }
}

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'overview',
      component: () => import('@/views/OverviewView.vue'),
      meta: { title: 'Overview', crumb: 'DFIR Portal / Overview', section: 'overview' },
    },
    {
      path: '/incidents',
      name: 'incidents',
      component: () => import('@/views/IncidentsView.vue'),
      meta: { title: 'Incidents', crumb: 'DFIR Portal / Incidents', section: 'incidents' },
    },
    {
      path: '/incidents/:id',
      name: 'incident',
      component: () => import('@/views/IncidentDetailView.vue'),
      props: true,
      meta: { section: 'incidents' },
    },
    {
      path: '/team',
      name: 'team',
      component: () => import('@/views/TeamView.vue'),
      meta: { title: 'Team & on-call', crumb: 'DFIR Portal / Organization', section: 'team' },
    },
    {
      path: '/reports',
      name: 'reports',
      component: () => import('@/views/ReportsView.vue'),
      meta: { title: 'Reports', crumb: 'DFIR Portal / Operations', section: 'reports' },
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})
