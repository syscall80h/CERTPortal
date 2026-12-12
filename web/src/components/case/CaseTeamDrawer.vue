<script setup lang="ts">
import { computed, reactive, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { CircleAlert } from 'lucide-vue-next'
import type { CaseDetail } from '@/types/portal'
import { usePortalStore } from '@/stores/portal'
import { useSubmit } from '@/composables/useSubmit'
import { useToast } from '@/composables/useToast'
import SideDrawer from '@/components/ui/SideDrawer.vue'
import BaseButton from '@/components/ui/BaseButton.vue'

const props = defineProps<{ open: boolean; incident: CaseDetail }>()
const emit = defineEmits<{ close: []; saved: [detail: CaseDetail] }>()

const store = usePortalStore()
const { members } = storeToRefs(store)
const toast = useToast()
const { busy, error, run, reset } = useSubmit()

const form = reactive({
  leadId: null as number | null,
  leadRole: 'Lead',
  /** userId → case role, for assigned analysts. */
  analysts: {} as Record<number, string>,
})

watch(
  () => props.open,
  (open) => {
    if (!open) return
    reset()
    const lead = props.incident.team.find((member) => member.isLead)
    form.leadId = lead?.userId ?? null
    form.leadRole = lead?.caseRole || 'Lead'
    form.analysts = Object.fromEntries(
      props.incident.team.filter((member) => !member.isLead).map((member) => [member.userId, member.caseRole]),
    )
  },
  { immediate: true },
)

/** Active members, plus inactive ones already on the case (they can stay). */
const choices = computed(() => {
  const onCase = new Set(props.incident.team.map((member) => member.userId))
  return members.value.filter((member) => member.isActive || onCase.has(member.id))
})

function toggle(userId: number, checked: boolean): void {
  if (checked) form.analysts[userId] = form.analysts[userId] ?? ''
  else delete form.analysts[userId]
}

async function submit(): Promise<void> {
  const saved = await run(() =>
    store.setTeam(props.incident.id, {
      leadId: form.leadId,
      leadRole: form.leadRole.trim() || 'Lead',
      analysts: Object.entries(form.analysts)
        .map(([userId, caseRole]) => ({ userId: Number(userId), caseRole: caseRole.trim() }))
        .filter((assignment) => assignment.userId !== form.leadId),
    }),
  )
  if (!saved) return
  toast.show(`${saved.codename} team updated`)
  emit('saved', saved)
}
</script>

<template>
  <SideDrawer
    :open="open"
    title="Assign the case team"
    :context="`${incident.reference} · ${incident.codename}`"
    :busy="busy"
    @close="emit('close')"
  >
    <form id="team-form" class="form" @submit.prevent="submit">
      <div class="form__row">
        <div class="field">
          <label for="team-lead" class="field__label">Case lead</label>
          <select id="team-lead" v-model="form.leadId" class="select" data-autofocus>
            <option :value="null">No lead</option>
            <option v-for="member in choices" :key="member.id" :value="member.id">{{ member.displayName }}</option>
          </select>
        </div>
        <div class="field">
          <label for="team-lead-role" class="field__label">Lead role</label>
          <input id="team-lead-role" v-model="form.leadRole" class="input" maxlength="120" />
        </div>
      </div>

      <fieldset class="analysts">
        <legend class="field__label">Analysts</legend>
        <p v-if="choices.length === 0" class="field__hint">No team member yet. Add members from the Team page.</p>
        <div v-for="member in choices" :key="member.id" class="analyst" :class="{ 'analyst--lead': member.id === form.leadId }">
          <label class="check">
            <input
              type="checkbox"
              :checked="member.id in form.analysts || member.id === form.leadId"
              :disabled="member.id === form.leadId"
              @change="toggle(member.id, ($event.target as HTMLInputElement).checked)"
            />
            {{ member.displayName }}
            <span v-if="!member.isActive" class="field__hint">(inactive)</span>
          </label>
          <input
            v-if="member.id in form.analysts && member.id !== form.leadId"
            v-model="form.analysts[member.id]"
            class="input analyst__role"
            maxlength="120"
            placeholder="Role: forensic, malware…"
            :aria-label="`Role of ${member.displayName} on the case`"
          />
          <span v-else-if="member.id === form.leadId" class="field__hint">Lead</span>
        </div>
      </fieldset>

      <p v-if="error" class="form-error" role="alert"><CircleAlert :size="16" aria-hidden="true" />{{ error }}</p>
    </form>

    <template #footer>
      <BaseButton :disabled="busy" @click="emit('close')">Cancel</BaseButton>
      <BaseButton type="submit" form="team-form" variant="primary" :disabled="busy">{{ busy ? 'Saving…' : 'Save team' }}</BaseButton>
    </template>
  </SideDrawer>
</template>

<style scoped>
.analysts {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 0;
  padding: 0;
  border: 0;
}

.analysts legend {
  margin-bottom: 6px;
}

.analyst {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 38px;
}

.analyst .check {
  flex: 1 1 50%;
}

.analyst__role {
  flex: 1 1 50%;
  min-height: 32px;
  padding: 5px 9px;
}
</style>
