<script setup lang="ts">
import { computed, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { ArrowDown, ArrowUp, Pencil, Plus, Users } from 'lucide-vue-next'
import type { Member } from '@/types/portal'
import { membersApi } from '@/services/api'
import { errorMessage } from '@/services/http'
import { useToast } from '@/composables/useToast'
import { usePortalStore } from '@/stores/portal'
import { ROLE_LABELS, useSessionStore } from '@/stores/session'
import { formatRelative } from '@/domain/format'
import { useNow } from '@/composables/useNow'
import PanelCard from '@/components/ui/PanelCard.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import PersonAvatar from '@/components/ui/PersonAvatar.vue'
import SoftTag from '@/components/ui/SoftTag.vue'
import RotationList from '@/components/team/RotationList.vue'
import MemberDrawer from '@/components/team/MemberDrawer.vue'

const store = usePortalStore()
const session = useSessionStore()
const { members, overview } = storeToRefs(store)
const now = useNow()
const toast = useToast()

const showInactive = ref(false)
const drawerOpen = ref(false)
const editing = ref<Member | null>(null)

const canManage = computed(() => session.can('lead'))
const visible = computed(() => members.value.filter((member) => showInactive.value || member.isActive))
const inactiveCount = computed(() => members.value.filter((member) => !member.isActive).length)

function openNew(): void {
  editing.value = null
  drawerOpen.value = true
}

function openEdit(member: Member): void {
  editing.value = member
  drawerOpen.value = true
}

/** Moves an active member one place in the planning column order. */
async function move(member: Member, delta: number): Promise<void> {
  const order = members.value.filter((item) => item.isActive).map((item) => item.id)
  const index = order.indexOf(member.id)
  const target = index + delta
  if (index < 0 || target < 0 || target >= order.length) return
  ;[order[index], order[target]] = [order[target]!, order[index]!]
  try {
    members.value = await membersApi.order(order)
  } catch (error) {
    toast.show(errorMessage(error), 'error')
  }
}

const activeIds = computed(() => members.value.filter((member) => member.isActive).map((member) => member.id))

async function onSaved(): Promise<void> {
  drawerOpen.value = false
  await Promise.all([store.refreshMembers(), store.refreshOverview()])
}
</script>

<template>
  <div class="team">
    <PanelCard
      flush
      title="Members"
      :meta="`${members.length - inactiveCount} active`"
      :description="canManage ? 'The order here is the column order of the planning.' : undefined"
      class="team__members"
    >
      <template #actions>
        <label v-if="inactiveCount" class="check check--small">
          <input v-model="showInactive" type="checkbox" />Show inactive ({{ inactiveCount }})
        </label>
        <BaseButton v-if="canManage" size="sm" variant="primary" @click="openNew">
          <Plus :size="14" aria-hidden="true" />Add member
        </BaseButton>
      </template>
      <EmptyState
        v-if="visible.length === 0"
        :icon="Users"
        title="No team member yet"
        description="Members appear when they first sign in with the directory, or when a lead adds them."
      />
      <div v-else class="table-scroll">
        <table class="data-table members">
          <caption class="visually-hidden">Team members</caption>
          <thead>
            <tr>
              <th scope="col">Member</th>
              <th scope="col">Job title</th>
              <th scope="col">Role</th>
              <th scope="col">Last sign-in</th>
              <th v-if="canManage" scope="col"><span class="visually-hidden">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="member in visible" :key="member.id" :class="{ inactive: !member.isActive }">
              <td>
                <div class="member">
                  <PersonAvatar :name="member.displayName" :accent="member.avatarColor" shape="square" :size="30" />
                  <div>
                    <p class="member__name">{{ member.displayName }}</p>
                    <p class="member__username mono">{{ member.username }}</p>
                  </div>
                </div>
              </td>
              <td>{{ member.jobTitle ?? '—' }}</td>
              <td>
                <SoftTag v-if="!member.isActive" tone="neutral">Inactive</SoftTag>
                <span v-else>{{ ROLE_LABELS[member.role] }}</span>
              </td>
              <td class="muted">{{ member.lastLoginAt ? formatRelative(member.lastLoginAt, now) : 'Never' }}</td>
              <td v-if="canManage" class="row-actions">
                <template v-if="member.isActive">
                  <button
                    type="button"
                    class="icon-button"
                    :aria-label="`Move ${member.displayName} left in the planning`"
                    title="Earlier in the planning"
                    :disabled="activeIds[0] === member.id"
                    @click="move(member, -1)"
                  >
                    <ArrowUp :size="14" aria-hidden="true" />
                  </button>
                  <button
                    type="button"
                    class="icon-button"
                    :aria-label="`Move ${member.displayName} right in the planning`"
                    title="Later in the planning"
                    :disabled="activeIds.at(-1) === member.id"
                    @click="move(member, 1)"
                  >
                    <ArrowDown :size="14" aria-hidden="true" />
                  </button>
                </template>
                <button type="button" class="icon-button" :aria-label="`Edit ${member.displayName}`" @click="openEdit(member)">
                  <Pencil :size="14" aria-hidden="true" />
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </PanelCard>

    <PanelCard title="This week" description="Rotation from the planning" class="team__rotation">
      <RotationList :slots="overview?.rotation ?? []" />
    </PanelCard>

    <MemberDrawer :open="drawerOpen" :member="editing" @close="drawerOpen = false" @saved="onSaved" />
  </div>
</template>

<style scoped>
.team {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 18px;
  animation: fade-in 250ms var(--ease-out);
}

.team__members {
  flex: 3 1 560px;
  min-width: 0;
}

.team__rotation {
  flex: 1 1 260px;
}

.members {
  min-width: 560px;
}

.member {
  display: flex;
  align-items: center;
  gap: 10px;
}

.member p {
  margin: 0;
}

.member__name {
  font-weight: 600;
}

.member__username {
  font-size: 11.5px;
  color: var(--c-ink-subtle);
}

.inactive td {
  color: var(--c-ink-subtle);
}

.muted {
  color: var(--c-ink-subtle);
}

.row-actions {
  white-space: nowrap;
  text-align: right;
}

.check--small {
  font-size: 12.5px;
}
</style>
