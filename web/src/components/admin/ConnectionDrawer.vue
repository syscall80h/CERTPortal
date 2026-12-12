<script setup lang="ts">
import { computed, reactive, watch } from 'vue'
import { CircleAlert } from 'lucide-vue-next'
import type { Connection, ConnectionInput, ConnectionKind } from '@/types/portal'
import { integrationsApi } from '@/services/api'
import { useSubmit } from '@/composables/useSubmit'
import { useToast } from '@/composables/useToast'
import SideDrawer from '@/components/ui/SideDrawer.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import { KIND_LABELS } from './kinds'

const props = defineProps<{ open: boolean; connection?: Connection | null }>()
const emit = defineEmits<{ close: []; saved: [connection: Connection] }>()

const toast = useToast()
const { busy, error, run, reset } = useSubmit()
const form = reactive({
  kind: 'rtir' as ConnectionKind,
  name: '',
  baseUrl: '',
  secret: '',
  enabled: true,
  queue: 'Incidents',
  classificationField: 'Classification',
  verifyTls: true,
  caCert: '',
})

const isEdit = computed(() => Boolean(props.connection))
const isHttp = computed(() => form.kind !== 'velociraptor')
const secretLabel = computed(() =>
  form.kind === 'rtir' ? 'API token (REST2)' : form.kind === 'iris' ? 'API key' : 'API client file (api.config.yaml)',
)

watch(
  () => props.open,
  (open) => {
    if (!open) return
    reset()
    const current = props.connection
    Object.assign(form, {
      kind: current?.kind ?? 'rtir',
      name: current?.name ?? '',
      baseUrl: current?.kind !== 'velociraptor' ? (current?.baseUrl ?? '') : '',
      secret: '',
      enabled: current?.enabled ?? true,
      queue: current?.settings.queue ?? 'Incidents',
      classificationField: current?.settings.classificationField ?? 'Classification',
      verifyTls: current?.settings.verifyTls ?? true,
      caCert: current?.settings.caCert ?? '',
    })
  },
  { immediate: true },
)

async function loadFile(event: Event): Promise<void> {
  const file = (event.target as HTMLInputElement).files?.[0]
  if (file) form.secret = await file.text()
}

async function submit(): Promise<void> {
  const body: ConnectionInput = {
    name: form.name.trim(),
    baseUrl: isHttp.value ? form.baseUrl.trim() : null,
    settings: {
      queue: form.queue.trim() || 'Incidents',
      classificationField: form.classificationField.trim() || 'Classification',
      verifyTls: form.verifyTls,
      caCert: form.verifyTls ? form.caCert.trim() : '',
    },
    enabled: form.enabled,
    secret: form.secret.trim() || null,
  }
  const saved = await run(() =>
    props.connection
      ? integrationsApi.update(props.connection.id, body)
      : integrationsApi.create({ ...body, kind: form.kind }),
  )
  if (!saved) return
  form.secret = ''
  toast.show(isEdit.value ? `${saved.name} updated` : `${saved.name} added`)
  emit('saved', saved)
}
</script>

<template>
  <SideDrawer
    :open="open"
    :title="isEdit ? 'Edit connection' : 'Add a connection'"
    :context="connection ? KIND_LABELS[connection.kind] : ''"
    :busy="busy"
    @close="emit('close')"
  >
    <form id="connection-form" class="form" autocomplete="off" @submit.prevent="submit">
      <p class="form__intro">
        The portal only reads from the tools. Credentials are encrypted in the database and are never sent back to the
        browser.
      </p>

      <div v-if="!isEdit" class="field">
        <label for="connection-kind" class="field__label">Tool</label>
        <select id="connection-kind" v-model="form.kind" class="select" data-autofocus>
          <option v-for="(label, kind) in KIND_LABELS" :key="kind" :value="kind">{{ label }}</option>
        </select>
      </div>

      <div class="field">
        <label for="connection-name" class="field__label">Name</label>
        <input
          id="connection-name"
          v-model="form.name"
          class="input"
          required
          maxlength="120"
          placeholder="e.g. RTIR production"
          :data-autofocus="isEdit ? '' : undefined"
        />
      </div>

      <div v-if="isHttp" class="field">
        <label for="connection-url" class="field__label">URL</label>
        <input
          id="connection-url"
          v-model="form.baseUrl"
          class="input mono"
          type="url"
          required
          maxlength="500"
          :placeholder="form.kind === 'rtir' ? 'https://rt.example.org' : 'https://iris.example.org'"
        />
      </div>

      <div v-if="form.kind === 'rtir'" class="form__row">
        <div class="field">
          <label for="connection-queue" class="field__label">Incident queue</label>
          <input id="connection-queue" v-model="form.queue" class="input" maxlength="200" />
        </div>
        <div class="field">
          <label for="connection-classification" class="field__label">Classification field</label>
          <input id="connection-classification" v-model="form.classificationField" class="input" maxlength="200" />
        </div>
      </div>

      <div class="field">
        <label for="connection-secret" class="field__label">{{ secretLabel }}</label>
        <textarea
          v-if="form.kind === 'velociraptor'"
          id="connection-secret"
          v-model="form.secret"
          class="textarea mono secret"
          rows="6"
          spellcheck="false"
          :required="!connection?.hasSecret"
          :placeholder="connection?.hasSecret ? '•••• saved. Paste or load a new file to replace it.' : 'Paste the file, or load it below'"
        />
        <input
          v-else
          id="connection-secret"
          v-model="form.secret"
          class="input mono"
          type="password"
          autocomplete="new-password"
          :required="!connection?.hasSecret"
          :placeholder="connection?.hasSecret ? '•••• saved. Type a new one to replace it.' : ''"
        />
        <input
          v-if="form.kind === 'velociraptor'"
          type="file"
          accept=".yaml,.yml,.conf,text/yaml"
          class="file"
          aria-label="Load the API client file"
          @change="loadFile"
        />
        <p v-if="form.kind === 'velociraptor'" class="field__hint">
          Generate it on the server with
          <code>velociraptor --config server.config.yaml config api_client --name certportal --role api api.config.yaml</code>.
          The <code>api</code> role can read client information but cannot start collections.
        </p>
      </div>

      <template v-if="isHttp">
        <label class="check">
          <input v-model="form.verifyTls" type="checkbox" />
          Verify the TLS certificate
        </label>
        <div v-if="form.verifyTls" class="field">
          <label for="connection-ca" class="field__label">Internal CA certificate (optional, PEM)</label>
          <textarea
            id="connection-ca"
            v-model="form.caCert"
            class="textarea mono secret"
            rows="4"
            spellcheck="false"
            placeholder="-----BEGIN CERTIFICATE-----"
          />
        </div>
        <p v-else class="field__hint field__hint--warn">
          Without verification, anyone on the network path can read the credential. Use it only for a test.
        </p>
      </template>

      <label class="check">
        <input v-model="form.enabled" type="checkbox" />
        Enabled (synchronised every 5 minutes)
      </label>

      <p v-if="error" class="form-error" role="alert"><CircleAlert :size="16" aria-hidden="true" />{{ error }}</p>
    </form>
    <template #footer>
      <BaseButton :disabled="busy" @click="emit('close')">Cancel</BaseButton>
      <BaseButton type="submit" form="connection-form" variant="primary" :disabled="busy">
        {{ busy ? 'Saving…' : isEdit ? 'Save' : 'Add connection' }}
      </BaseButton>
    </template>
  </SideDrawer>
</template>

<style scoped>
.secret {
  font-size: 12px;
}

.file {
  margin-top: 6px;
  font-size: 12.5px;
}

.field__hint code {
  font-size: 11.5px;
  word-break: break-all;
}

.field__hint--warn {
  color: var(--c-danger-fg);
}
</style>
