<script setup lang="ts">
import { computed, reactive, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { CircleAlert } from 'lucide-vue-next'
import type { CaseDetail, CaseInput, CasePrefill, Incident, Priority } from '@/types/portal'
import { usePortalStore } from '@/stores/portal'
import { useToast } from '@/composables/useToast'
import { useSubmit } from '@/composables/useSubmit'
import { clientsApi } from '@/services/api'
import SideDrawer from '@/components/ui/SideDrawer.vue'
import BaseButton from '@/components/ui/BaseButton.vue'

/** Opens a new case, or edits the metadata of `incident` when given. */
const props = defineProps<{ open: boolean; incident?: Incident; prefill?: CasePrefill }>()
const emit = defineEmits<{ close: []; saved: [detail: CaseDetail] }>()

const store = usePortalStore()
const { clients, incidentTypes } = storeToRefs(store)
const toast = useToast()
const { busy, error, run, reset } = useSubmit()

const NEW_CLIENT = -1
const PRIORITIES: Priority[] = ['P1', 'P2', 'P3']

const form = reactive({
  clientId: 0,
  newClientName: '',
  incidentType: '',
  priority: 'P2' as Priority,
  codename: '',
  hoursBudget: 0,
  contractLabel: '',
  billingLabel: '',
  drpsTags: '',
  rtirTicketId: '',
  irisCaseId: '',
})

const isEdit = computed(() => props.incident !== undefined)

watch(
  () => props.open,
  (open) => {
    if (!open) return
    reset()
    const current = props.incident
    Object.assign(form, {
      clientId: current?.client.id ?? clients.value[0]?.id ?? NEW_CLIENT,
      newClientName: '',
      incidentType: current?.incidentType ?? '',
      priority: current?.priority ?? 'P2',
      codename: current?.codename ?? '',
      hoursBudget: current?.hoursBudget ?? 0,
      contractLabel: current?.contractLabel ?? '',
      billingLabel: current?.billingLabel ?? '',
      drpsTags: current?.drpsTags.join(', ') ?? '',
      rtirTicketId: current?.rtirTicketId ?? '',
      irisCaseId: current?.irisCaseId ?? '',
    })
    if (!current && props.prefill) applyPrefill(props.prefill)
  },
  { immediate: true },
)

function applyPrefill(prefill: CasePrefill): void {
  const name = prefill.clientName?.trim()
  if (name) {
    const known = clients.value.find((client) => client.name.toLowerCase() === name.toLowerCase())
    form.clientId = known?.id ?? NEW_CLIENT
    form.newClientName = known ? '' : name
  }
  form.incidentType = prefill.incidentType ?? ''
  form.rtirTicketId = prefill.rtirTicketId ?? ''
  form.irisCaseId = prefill.irisCaseId ?? ''
}

function payload(clientId: number): CaseInput {
  return {
    clientId,
    incidentType: form.incidentType.trim(),
    priority: form.priority,
    codename: form.codename.trim() || null,
    hoursBudget: Number(form.hoursBudget) || 0,
    contractLabel: form.contractLabel.trim(),
    billingLabel: form.billingLabel.trim(),
    drpsTags: form.drpsTags
      .split(',')
      .map((tag) => tag.trim())
      .filter(Boolean),
    rtirTicketId: form.rtirTicketId.trim() || null,
    irisCaseId: form.irisCaseId.trim() || null,
  }
}

async function submit(): Promise<void> {
  const saved = await run(async () => {
    let clientId = form.clientId
    if (clientId === NEW_CLIENT) {
      clientId = (await clientsApi.create(form.newClientName.trim())).id
      await store.refreshClients()
      form.clientId = clientId
    }
    const body = payload(clientId)
    if (props.incident) return store.updateIncident(props.incident.id, body)
    return store.createIncident(body)
  })
  if (!saved) return
  toast.show(isEdit.value ? `${saved.codename} updated` : `${saved.reference} · ${saved.codename} opened`)
  emit('saved', saved)
}
</script>

<template>
  <SideDrawer
    :open="open"
    :title="isEdit ? 'Edit case details' : 'Open a new incident'"
    :context="incident ? `${incident.reference} · ${incident.codename}` : ''"
    :busy="busy"
    @close="emit('close')"
  >
    <form id="case-form" class="form" @submit.prevent="submit">
      <p v-if="!isEdit" class="form__intro">
        The reference and codename are generated. Link the RTIR ticket or DFIR-IRIS case if it already exists.
      </p>

      <div class="field">
        <label for="case-client" class="field__label">Client</label>
        <select id="case-client" v-model.number="form.clientId" class="select" required data-autofocus>
          <option v-for="client in clients" :key="client.id" :value="client.id">{{ client.name }}</option>
          <option :value="NEW_CLIENT">New client…</option>
        </select>
      </div>
      <div v-if="form.clientId === NEW_CLIENT" class="field">
        <label for="case-new-client" class="field__label">New client name</label>
        <input id="case-new-client" v-model="form.newClientName" class="input" required maxlength="200" />
      </div>

      <div class="form__row">
        <div class="field">
          <label for="case-type" class="field__label">Incident type</label>
          <input id="case-type" v-model="form.incidentType" class="input" list="case-types" required maxlength="120" />
          <datalist id="case-types">
            <option v-for="type in incidentTypes" :key="type" :value="type" />
          </datalist>
        </div>
        <div class="field">
          <label for="case-priority" class="field__label">Priority</label>
          <select id="case-priority" v-model="form.priority" class="select">
            <option v-for="priority in PRIORITIES" :key="priority" :value="priority">{{ priority }}</option>
          </select>
        </div>
      </div>

      <div class="field">
        <label for="case-codename" class="field__label">Codename</label>
        <input
          id="case-codename"
          v-model="form.codename"
          class="input mono"
          maxlength="80"
          :required="isEdit"
          :placeholder="isEdit ? '' : 'Generated if left empty'"
        />
      </div>

      <div class="form__row">
        <div class="field">
          <label for="case-contract" class="field__label">Contract</label>
          <input id="case-contract" v-model="form.contractLabel" class="input" maxlength="200" />
        </div>
        <div class="field">
          <label for="case-budget" class="field__label">Hours budget</label>
          <input id="case-budget" v-model.number="form.hoursBudget" class="input mono" type="number" min="0" step="0.5" />
        </div>
      </div>

      <div class="field">
        <label for="case-billing" class="field__label">Billing</label>
        <input id="case-billing" v-model="form.billingLabel" class="input" maxlength="200" placeholder="e.g. Monthly · Q3" />
      </div>

      <div class="field">
        <label for="case-tags" class="field__label">DRPS tags</label>
        <input id="case-tags" v-model="form.drpsTags" class="input" placeholder="Leaks, Forensic" />
        <span class="field__hint">Separate tags with commas.</span>
      </div>

      <div class="form__row">
        <div class="field">
          <label for="case-rtir" class="field__label">RTIR ticket</label>
          <input id="case-rtir" v-model="form.rtirTicketId" class="input mono" maxlength="64" />
        </div>
        <div class="field">
          <label for="case-iris" class="field__label">DFIR-IRIS case</label>
          <input id="case-iris" v-model="form.irisCaseId" class="input mono" maxlength="64" />
        </div>
      </div>

      <p v-if="error" class="form-error" role="alert"><CircleAlert :size="16" aria-hidden="true" />{{ error }}</p>
    </form>

    <template #footer>
      <BaseButton :disabled="busy" @click="emit('close')">Cancel</BaseButton>
      <BaseButton type="submit" form="case-form" variant="primary" :disabled="busy">
        {{ busy ? 'Saving…' : isEdit ? 'Save' : 'Open incident' }}
      </BaseButton>
    </template>
  </SideDrawer>
</template>
