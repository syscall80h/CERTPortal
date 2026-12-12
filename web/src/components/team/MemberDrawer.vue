<script setup lang="ts">
import { computed, reactive, watch } from 'vue'
import { CircleAlert } from 'lucide-vue-next'
import type { AvatarColor, Member } from '@/types/portal'
import { membersApi } from '@/services/api'
import { useSubmit } from '@/composables/useSubmit'
import { useToast } from '@/composables/useToast'
import { ROLE_LABELS } from '@/stores/session'
import SideDrawer from '@/components/ui/SideDrawer.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import PersonAvatar from '@/components/ui/PersonAvatar.vue'

const props = defineProps<{ open: boolean; member?: Member | null }>()
const emit = defineEmits<{ close: []; saved: [member: Member] }>()

const COLORS: AvatarColor[] = ['blue', 'purple', 'amber', 'teal', 'green', 'red', 'neutral']

const toast = useToast()
const { busy, error, run, reset } = useSubmit()
const form = reactive({
  username: '',
  displayName: '',
  email: '',
  jobTitle: '',
  avatarColor: 'blue' as AvatarColor,
  isActive: true,
})
const isEdit = computed(() => Boolean(props.member))

watch(
  () => props.open,
  (open) => {
    if (!open) return
    reset()
    const member = props.member
    Object.assign(form, {
      username: member?.username ?? '',
      displayName: member?.displayName ?? '',
      email: member?.email ?? '',
      jobTitle: member?.jobTitle ?? '',
      avatarColor: member?.avatarColor ?? 'blue',
      isActive: member?.isActive ?? true,
    })
  },
  { immediate: true },
)

async function submit(): Promise<void> {
  const body = {
    displayName: form.displayName.trim(),
    email: form.email.trim() || null,
    jobTitle: form.jobTitle.trim() || null,
    avatarColor: form.avatarColor,
  }
  const saved = await run(() =>
    props.member
      ? membersApi.update(props.member.id, { ...body, isActive: form.isActive })
      : membersApi.create({ ...body, username: form.username.trim() }),
  )
  if (!saved) return
  toast.show(isEdit.value ? `${saved.displayName} updated` : `${saved.displayName} added to the team`)
  emit('saved', saved)
}
</script>

<template>
  <SideDrawer :open="open" :title="isEdit ? 'Edit team member' : 'Add a team member'" :busy="busy" @close="emit('close')">
    <form id="member-form" class="form" @submit.prevent="submit">
      <p v-if="!isEdit" class="form__intro">
        Add a directory user before their first sign-in so they can be planned and assigned. Their role comes from the
        directory groups when they sign in.
      </p>
      <div class="field">
        <label for="member-username" class="field__label">Directory username</label>
        <input
          id="member-username"
          v-model="form.username"
          class="input mono"
          required
          maxlength="128"
          :disabled="isEdit"
          :data-autofocus="isEdit ? undefined : ''"
        />
      </div>
      <div class="field">
        <label for="member-name" class="field__label">Display name</label>
        <input id="member-name" v-model="form.displayName" class="input" required maxlength="200" />
      </div>
      <div class="form__row">
        <div class="field">
          <label for="member-title" class="field__label">Job title</label>
          <input id="member-title" v-model="form.jobTitle" class="input" maxlength="120" placeholder="Forensic analyst" />
        </div>
        <div class="field">
          <label for="member-email" class="field__label">Email</label>
          <input id="member-email" v-model="form.email" class="input" type="email" maxlength="320" />
        </div>
      </div>
      <fieldset class="colors">
        <legend class="field__label">Avatar colour</legend>
        <label v-for="color in COLORS" :key="color" class="color" :title="color">
          <input v-model="form.avatarColor" type="radio" name="avatar-color" :value="color" class="visually-hidden" />
          <PersonAvatar :name="form.displayName || form.username || '?'" :accent="color" :size="30" />
          <span class="visually-hidden">{{ color }}</span>
        </label>
      </fieldset>
      <label v-if="isEdit" class="check">
        <input v-model="form.isActive" type="checkbox" />
        Active member (inactive members leave the planning and assignment lists, and their sessions end)
      </label>
      <p v-if="member" class="field__hint">Role: {{ ROLE_LABELS[member.role] }}, from the directory.</p>
      <p v-if="error" class="form-error" role="alert"><CircleAlert :size="16" aria-hidden="true" />{{ error }}</p>
    </form>
    <template #footer>
      <BaseButton :disabled="busy" @click="emit('close')">Cancel</BaseButton>
      <BaseButton type="submit" form="member-form" variant="primary" :disabled="busy">
        {{ busy ? 'Saving…' : isEdit ? 'Save' : 'Add member' }}
      </BaseButton>
    </template>
  </SideDrawer>
</template>

<style scoped>
.colors {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 0;
  padding: 0;
  border: 0;
}

.colors legend {
  width: 100%;
  margin-bottom: 6px;
}

.color {
  padding: 3px;
  border: 2px solid transparent;
  border-radius: 50%;
  cursor: pointer;
}

.color:has(input:checked) {
  border-color: var(--c-blue);
}

.color:has(input:focus-visible) {
  outline: 2px solid var(--c-blue);
  outline-offset: 2px;
}
</style>
