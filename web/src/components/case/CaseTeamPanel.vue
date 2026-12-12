<script setup lang="ts">
import type { CaseDetail } from '@/types/portal'
import { formatHours } from '@/domain/format'
import PanelCard from '@/components/ui/PanelCard.vue'
import PersonAvatar from '@/components/ui/PersonAvatar.vue'

defineProps<{ incident: CaseDetail; canManage: boolean }>()
const emit = defineEmits<{ editTeam: []; editContacts: [] }>()
</script>

<template>
  <PanelCard title="Analysts & client">
    <template v-if="canManage" #actions>
      <button type="button" class="link-button" @click="emit('editTeam')">Assign</button>
    </template>

    <ul v-if="incident.team.length" class="people" aria-label="Case team">
      <li v-for="member in incident.team" :key="member.userId" class="person">
        <PersonAvatar :name="member.displayName" :size="30" :accent="member.isLead ? 'blue' : member.avatarColor" />
        <div class="person__text">
          <p class="person__name">{{ member.displayName }}</p>
          <p class="person__role">{{ member.isLead ? 'Case lead' : member.caseRole || 'Analyst' }}</p>
        </div>
        <span class="person__hours mono" :title="`${formatHours(member.hoursRaw)} actual`">{{ formatHours(member.hoursWeighted) }}</span>
      </li>
    </ul>
    <p v-else class="empty-line">No one is assigned yet.</p>

    <dl class="facts">
      <div class="fact"><dt>Client</dt><dd>{{ incident.client.name }}</dd></div>
      <div class="fact"><dt>Contract</dt><dd>{{ incident.contractLabel || '—' }}</dd></div>
      <div class="fact"><dt>PM</dt><dd>{{ incident.projectManager ?? '—' }}</dd></div>
      <div class="fact"><dt>Billing</dt><dd>{{ incident.billingLabel || '—' }}</dd></div>
    </dl>

    <div class="contacts">
      <div class="contacts__head">
        <h3 class="contacts__title">Client contacts</h3>
        <button v-if="canManage" type="button" class="link-button" @click="emit('editContacts')">Edit</button>
      </div>
      <ul v-if="incident.contacts.length" class="contacts__list">
        <li v-for="contact in incident.contacts" :key="contact.id" class="contact">
          <span class="contact__name">{{ contact.name }}<span v-if="contact.isPm" class="contact__pm">PM</span></span>
          <span class="contact__meta">{{ [contact.title, contact.email, contact.phone].filter(Boolean).join(' · ') }}</span>
        </li>
      </ul>
      <p v-else class="empty-line">No contact linked.</p>
    </div>
  </PanelCard>
</template>

<style scoped>
.people {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.person {
  display: flex;
  align-items: center;
  gap: 10px;
}

.person__text {
  flex: 1;
  min-width: 0;
}

.person__text p {
  margin: 0;
}

.person__name {
  font-size: 13px;
  font-weight: 600;
}

.person__role {
  font-size: 11.5px;
  color: var(--c-ink-subtle);
}

.person__hours {
  font-size: 11.5px;
  color: var(--c-ink-muted);
}

.facts {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 14px 0 0;
  padding-top: 13px;
  border-top: 1px solid var(--c-line-soft);
}

.fact {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  font-size: 12.5px;
}

.fact dt {
  color: var(--c-ink-subtle);
}

.fact dd {
  margin: 0;
  font-weight: 600;
  text-align: right;
}
.empty-line {
  margin: 0;
  font-size: 12.5px;
  color: var(--c-ink-subtle);
}

.contacts {
  margin-top: 14px;
  padding-top: 13px;
  border-top: 1px solid var(--c-line-soft);
}

.contacts__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.contacts__title {
  font-size: 11.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--c-ink-subtle);
}

.contacts__list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.contact {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.contact__name {
  font-size: 13px;
  font-weight: 600;
}

.contact__pm {
  margin-left: 6px;
  padding: 1px 6px;
  border-radius: var(--radius-pill);
  background: var(--c-blue-100);
  color: var(--c-blue);
  font-size: 10.5px;
}

.contact__meta {
  font-size: 11.5px;
  color: var(--c-ink-subtle);
  overflow-wrap: anywhere;
}
</style>
