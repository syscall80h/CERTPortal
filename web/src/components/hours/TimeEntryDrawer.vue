<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { CircleAlert } from 'lucide-vue-next'
import type { TimeEntry, WeightPreview } from '@/types/portal'
import { timeApi } from '@/services/api'
import { usePortalStore } from '@/stores/portal'
import { useSessionStore } from '@/stores/session'
import { useSubmit } from '@/composables/useSubmit'
import { useToast } from '@/composables/useToast'
import { formatHours, todayIso } from '@/domain/format'
import { describeBreakdown } from '@/domain/hours'
import SideDrawer from '@/components/ui/SideDrawer.vue'
import BaseButton from '@/components/ui/BaseButton.vue'

const props = defineProps<{
  open: boolean
  /** Edit this entry instead of creating one. */
  entry?: TimeEntry | null
  /** Preselect a case. */
  caseId?: number
}>()
const emit = defineEmits<{ close: []; saved: [entry: TimeEntry] }>()

const store = usePortalStore()
const session = useSessionStore()
const { incidents, activeMembers } = storeToRefs(store)
const toast = useToast()
const { busy, error, run, reset } = useSubmit()

const form = reactive({ caseId: 0, userId: 0, day: todayIso(), start: '09:00', end: '12:00', comment: '' })
const preview = ref<WeightPreview | null>(null)
const previewError = ref<string | null>(null)

const isLead = computed(() => session.can('lead'))
const isEdit = computed(() => Boolean(props.entry))

/** Open cases first; the entry's own case stays selectable even if closed. */
const caseChoices = computed(() =>
  [...incidents.value].sort((a, b) => Number(a.status === 'billing') - Number(b.status === 'billing') || b.id - a.id),
)

/** Yourself when you are a team member; otherwise (break-glass account) the first analyst. */
function defaultUserId(): number {
  const me = session.user?.id
  return activeMembers.value.some((member) => member.id === me) ? me! : (activeMembers.value[0]?.id ?? 0)
}

watch(
  () => props.open,
  (open) => {
    if (!open) return
    reset()
    const entry = props.entry
    Object.assign(form, {
      caseId: entry?.caseId ?? props.caseId ?? caseChoices.value[0]?.id ?? 0,
      userId: entry?.userId ?? defaultUserId(),
      day: entry?.day ?? todayIso(),
      start: entry?.start ?? '09:00',
      end: entry?.end ?? '12:00',
      comment: entry?.comment ?? '',
    })
  },
  { immediate: true },
)

let previewTimer: ReturnType<typeof setTimeout> | undefined
let previewRequest = 0
watch(
  () => [form.day, form.start, form.end, props.open] as const,
  () => {
    clearTimeout(previewTimer)
    if (!props.open || !form.day || !form.start || !form.end) return
    previewTimer = setTimeout(async () => {
      const request = ++previewRequest
      try {
        const result = await timeApi.preview({ day: form.day, start: form.start, end: form.end })
        if (request !== previewRequest) return
        preview.value = result
        previewError.value = null
      } catch (failure) {
        if (request !== previewRequest) return
        preview.value = null
        previewError.value = failure instanceof Error ? failure.message : String(failure)
      }
    }, 250)
  },
  { immediate: true },
)

const crossesMidnight = computed(() => form.end <= form.start)

async function submit(): Promise<void> {
  const body = {
    caseId: form.caseId,
    userId: isLead.value ? form.userId : undefined,
    day: form.day,
    start: form.start,
    end: form.end,
    comment: form.comment.trim(),
  }
  const saved = await run(() => (props.entry ? timeApi.update(props.entry.id, body) : timeApi.create(body)))
  if (!saved) return
  toast.show(`${formatHours(saved.hoursWeighted)} weighted ${isEdit.value ? 'updated' : 'logged'} on ${saved.caseReference}`)
  emit('saved', saved)
}
</script>

<template>
  <SideDrawer :open="open" :title="isEdit ? 'Edit time entry' : 'Log hours'" :busy="busy" @close="emit('close')">
    <form id="time-form" class="form" @submit.prevent="submit">
      <div class="field">
        <label for="time-case" class="field__label">Incident</label>
        <select id="time-case" v-model.number="form.caseId" class="select" required data-autofocus>
          <option v-for="incident in caseChoices" :key="incident.id" :value="incident.id">
            {{ incident.reference }} · {{ incident.codename }}{{ incident.status === 'billing' ? ' (closed)' : '' }}
          </option>
        </select>
      </div>

      <div v-if="isLead" class="field">
        <label for="time-member" class="field__label">Analyst</label>
        <select id="time-member" v-model.number="form.userId" class="select" :disabled="isEdit">
          <option v-for="member in activeMembers" :key="member.id" :value="member.id">{{ member.displayName }}</option>
        </select>
      </div>

      <div class="form__row">
        <div class="field">
          <label for="time-day" class="field__label">Date</label>
          <input id="time-day" v-model="form.day" class="input mono" type="date" required />
        </div>
        <div class="field">
          <label for="time-start" class="field__label">Start</label>
          <input id="time-start" v-model="form.start" class="input mono" type="time" step="300" required />
        </div>
        <div class="field">
          <label for="time-end" class="field__label">End</label>
          <input id="time-end" v-model="form.end" class="input mono" type="time" step="300" required />
        </div>
      </div>
      <p v-if="crossesMidnight && form.end !== form.start" class="field__hint">Ends the next day.</p>

      <div class="preview" aria-live="polite">
        <template v-if="preview">
          <p class="preview__figure mono">{{ formatHours(preview.hoursWeighted) }}</p>
          <p class="preview__caption">
            weighted, for {{ formatHours(preview.rawMinutes / 60) }} actual · {{ describeBreakdown(preview.breakdown) }}
          </p>
        </template>
        <p v-else-if="previewError" class="preview__caption preview__caption--error">{{ previewError }}</p>
        <p v-else class="preview__caption">Weighted hours appear here.</p>
      </div>

      <div class="field">
        <label for="time-comment" class="field__label">Comment</label>
        <textarea id="time-comment" v-model="form.comment" class="textarea" maxlength="500" placeholder="What was done" />
      </div>

      <p v-if="error" class="form-error" role="alert"><CircleAlert :size="16" aria-hidden="true" />{{ error }}</p>
    </form>

    <template #footer>
      <BaseButton :disabled="busy" @click="emit('close')">Cancel</BaseButton>
      <BaseButton type="submit" form="time-form" variant="primary" :disabled="busy || !form.caseId">
        {{ busy ? 'Saving…' : isEdit ? 'Save' : 'Log hours' }}
      </BaseButton>
    </template>
  </SideDrawer>
</template>

<style scoped>
.preview {
  padding: 12px 14px;
  border: 1px solid var(--c-line);
  border-radius: var(--radius);
  background: var(--c-blue-50);
}

.preview p {
  margin: 0;
}

.preview__figure {
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -0.02em;
}

.preview__caption {
  font-size: 12.5px;
  color: var(--c-ink-muted);
}

.preview__caption--error {
  color: var(--c-danger-fg);
}
</style>
