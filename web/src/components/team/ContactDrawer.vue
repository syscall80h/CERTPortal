<script setup lang="ts">
import { computed, reactive, watch } from 'vue'
import { CircleAlert } from 'lucide-vue-next'
import type { Contact } from '@/types/portal'
import { clientsApi } from '@/services/api'
import { useSubmit } from '@/composables/useSubmit'
import { useToast } from '@/composables/useToast'
import SideDrawer from '@/components/ui/SideDrawer.vue'
import BaseButton from '@/components/ui/BaseButton.vue'

const props = defineProps<{ open: boolean; clientId: number; clientName: string; contact?: Contact | null }>()
const emit = defineEmits<{ close: []; saved: [] }>()

const toast = useToast()
const { busy, error, run, reset } = useSubmit()
const form = reactive({ name: '', title: '', email: '', phone: '' })
const isEdit = computed(() => Boolean(props.contact))

watch(
  () => props.open,
  (open) => {
    if (!open) return
    reset()
    Object.assign(form, {
      name: props.contact?.name ?? '',
      title: props.contact?.title ?? '',
      email: props.contact?.email ?? '',
      phone: props.contact?.phone ?? '',
    })
  },
  { immediate: true },
)

async function submit(): Promise<void> {
  const body = {
    clientId: props.clientId,
    name: form.name.trim(),
    title: form.title.trim() || null,
    email: form.email.trim() || null,
    phone: form.phone.trim() || null,
  }
  const saved = await run(() =>
    props.contact ? clientsApi.updateContact(props.contact.id, body) : clientsApi.createContact(body),
  )
  if (!saved) return
  toast.show(isEdit.value ? `${saved.name} updated` : `${saved.name} added to ${props.clientName}`)
  emit('saved')
}
</script>

<template>
  <SideDrawer :open="open" :title="isEdit ? 'Edit contact' : 'Add a contact'" :context="clientName" :busy="busy" @close="emit('close')">
    <form id="contact-form" class="form" @submit.prevent="submit">
      <div class="field">
        <label for="contact-name" class="field__label">Name</label>
        <input id="contact-name" v-model="form.name" class="input" required maxlength="200" />
      </div>
      <div class="field">
        <label for="contact-title" class="field__label">Role</label>
        <input id="contact-title" v-model="form.title" class="input" maxlength="120" placeholder="CISO, PM…" />
      </div>
      <div class="form__row">
        <div class="field">
          <label for="contact-email" class="field__label">Email</label>
          <input id="contact-email" v-model="form.email" class="input" type="email" maxlength="320" />
        </div>
        <div class="field">
          <label for="contact-phone" class="field__label">Phone</label>
          <input id="contact-phone" v-model="form.phone" class="input" type="tel" maxlength="64" />
        </div>
      </div>
      <p v-if="error" class="form-error" role="alert"><CircleAlert :size="16" aria-hidden="true" />{{ error }}</p>
    </form>
    <template #footer>
      <BaseButton :disabled="busy" @click="emit('close')">Cancel</BaseButton>
      <BaseButton type="submit" form="contact-form" variant="primary" :disabled="busy">
        {{ busy ? 'Saving…' : isEdit ? 'Save' : 'Add contact' }}
      </BaseButton>
    </template>
  </SideDrawer>
</template>
