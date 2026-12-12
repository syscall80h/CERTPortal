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
const { clients } = storeToRefs(store)
const toast = useToast()
const { busy, error, run, reset } = useSubmit()

const form = reactive({ selected: [] as number[], pmId: null as number | null })

const contacts = computed(() => clients.value.find((client) => client.id === props.incident.client.id)?.contacts ?? [])

watch(
  () => props.open,
  (open) => {
    if (!open) return
    reset()
    form.selected = props.incident.contacts.map((contact) => contact.id)
    form.pmId = props.incident.contacts.find((contact) => contact.isPm)?.id ?? null
  },
  { immediate: true },
)

async function submit(): Promise<void> {
  const saved = await run(() =>
    store.setContacts(
      props.incident.id,
      form.selected.map((contactId) => ({ contactId, isPm: contactId === form.pmId })),
    ),
  )
  if (!saved) return
  toast.show('Client contacts updated')
  emit('saved', saved)
}
</script>

<template>
  <SideDrawer
    :open="open"
    title="Client contacts"
    :context="`${incident.reference} · ${incident.client.name}`"
    :busy="busy"
    @close="emit('close')"
  >
    <form id="contacts-form" class="form" @submit.prevent="submit">
      <p class="form__intro">Pick the contacts of {{ incident.client.name }} who follow this case, and its PM.</p>
      <p v-if="contacts.length === 0" class="field__hint">
        This client has no contact yet. Add them from <RouterLink to="/clients">Clients &amp; contacts</RouterLink>.
      </p>
      <table v-else class="data-table">
        <thead>
          <tr>
            <th scope="col">Follows</th>
            <th scope="col">Contact</th>
            <th scope="col">PM</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="contact in contacts" :key="contact.id">
            <td>
              <input
                v-model="form.selected"
                type="checkbox"
                class="check"
                :value="contact.id"
                :aria-label="`${contact.name} follows the case`"
              />
            </td>
            <td>
              <strong>{{ contact.name }}</strong>
              <div class="field__hint">{{ contact.title }}</div>
            </td>
            <td>
              <input
                v-model="form.pmId"
                type="radio"
                name="pm"
                :value="contact.id"
                :disabled="!form.selected.includes(contact.id)"
                :aria-label="`${contact.name} is the PM`"
              />
            </td>
          </tr>
        </tbody>
      </table>
      <p v-if="error" class="form-error" role="alert"><CircleAlert :size="16" aria-hidden="true" />{{ error }}</p>
    </form>

    <template #footer>
      <BaseButton :disabled="busy" @click="emit('close')">Cancel</BaseButton>
      <BaseButton type="submit" form="contacts-form" variant="primary" :disabled="busy || contacts.length === 0">
        {{ busy ? 'Saving…' : 'Save contacts' }}
      </BaseButton>
    </template>
  </SideDrawer>
</template>
