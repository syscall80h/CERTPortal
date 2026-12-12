<script setup lang="ts">
import { watch } from 'vue'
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
const toast = useToast()
const { busy, error, run, reset } = useSubmit()

watch(
  () => props.open,
  (open) => open && reset(),
)

async function submit(): Promise<void> {
  const saved = await run(() => store.setIncidentStatus(props.incident.id, 'cleaning'))
  if (!saved) return
  toast.show(`${saved.codename} moved to cleaning`)
  emit('saved', saved)
}
</script>

<template>
  <SideDrawer
    :open="open"
    title="Close the case"
    :context="`${incident.reference} · ${incident.codename}`"
    :busy="busy"
    @close="emit('close')"
  >
    <div class="form">
      <p class="form__intro">
        The case moves to <strong>Cleaning</strong>. Once cleaning is validated, set it to <strong>Billing</strong> from
        the status menu: billing is the closed state. You can still log hours and reopen it if needed.
      </p>
      <p v-if="error" class="form-error" role="alert"><CircleAlert :size="16" aria-hidden="true" />{{ error }}</p>
    </div>
    <template #footer>
      <BaseButton :disabled="busy" @click="emit('close')">Cancel</BaseButton>
      <BaseButton variant="primary" :disabled="busy" data-autofocus @click="submit">
        {{ busy ? 'Closing…' : 'Move to cleaning' }}
      </BaseButton>
    </template>
  </SideDrawer>
</template>
