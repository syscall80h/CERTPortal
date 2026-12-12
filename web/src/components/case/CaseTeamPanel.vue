<script setup lang="ts">
import type { CaseAnalyst, Incident } from '@/types/portal'
import { formatHours } from '@/domain/format'
import PanelCard from '@/components/ui/PanelCard.vue'
import PersonAvatar from '@/components/ui/PersonAvatar.vue'
import BaseButton from '@/components/ui/BaseButton.vue'

defineProps<{ incident: Incident; analysts: CaseAnalyst[] }>()
const emit = defineEmits<{ reassign: [] }>()
</script>

<template>
  <PanelCard title="Analysts & client">
    <ul class="people">
      <li class="person">
        <PersonAvatar :name="incident.lead" :size="30" accent="blue" />
        <div class="person__text">
          <p class="person__name">{{ incident.lead }}</p>
          <p class="person__role">Case lead</p>
        </div>
        <BaseButton size="sm" @click="emit('reassign')">Reassign</BaseButton>
      </li>
      <li v-for="analyst in analysts" :key="analyst.name" class="person">
        <PersonAvatar :name="analyst.name" :size="30" accent="neutral" />
        <div class="person__text">
          <p class="person__name">{{ analyst.name }}</p>
          <p class="person__role">{{ analyst.role }}</p>
        </div>
        <span class="person__hours mono">{{ formatHours(analyst.hours) }}</span>
      </li>
    </ul>
    <dl class="facts">
      <div class="fact"><dt>Client</dt><dd>{{ incident.client }}</dd></div>
      <div class="fact"><dt>Contract</dt><dd>{{ incident.contract }}</dd></div>
      <div class="fact"><dt>PM</dt><dd>{{ incident.projectManager }}</dd></div>
      <div class="fact"><dt>Billing</dt><dd>{{ incident.billing }}</dd></div>
    </dl>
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
</style>
