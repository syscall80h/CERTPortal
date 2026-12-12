<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { CircleAlert, LifeBuoy } from 'lucide-vue-next'
import { useSessionStore } from '@/stores/session'
import { useSubmit } from '@/composables/useSubmit'
import BaseButton from '@/components/ui/BaseButton.vue'

const session = useSessionStore()
const route = useRoute()
const router = useRouter()
const { busy, error, run, reset } = useSubmit()

const mode = ref<'directory' | 'break-glass'>('directory')
const username = ref('')
const password = ref('')

function switchMode(next: 'directory' | 'break-glass'): void {
  mode.value = next
  password.value = ''
  reset()
}

async function submit(): Promise<void> {
  const done = await run(async () => {
    if (mode.value === 'directory') await session.login(username.value.trim(), password.value)
    else await session.breakGlass(password.value)
    return true
  })
  password.value = ''
  if (done) {
    const target = typeof route.query.next === 'string' && route.query.next.startsWith('/') ? route.query.next : '/'
    await router.replace(target)
  }
}
</script>

<template>
  <main class="login">
    <section class="login__card" aria-labelledby="login-title">
      <div class="brand">
        <span class="brand__mark mono" aria-hidden="true">DF</span>
        <span class="brand__name">CERTPortal</span>
      </div>

      <template v-if="mode === 'directory'">
        <h1 id="login-title" class="login__title">Sign in</h1>
        <p class="login__intro">Use your directory account.</p>
      </template>
      <template v-else>
        <h1 id="login-title" class="login__title login__title--danger">
          <LifeBuoy :size="20" aria-hidden="true" />Emergency access
        </h1>
        <p class="login__intro">
          Break-glass account, for when the directory is unavailable. Every attempt is logged with your IP address.
        </p>
      </template>

      <form class="form" @submit.prevent="submit">
        <div v-if="mode === 'directory'" class="field">
          <label for="login-username" class="field__label">Username</label>
          <input
            id="login-username"
            v-model="username"
            class="input"
            autocomplete="username"
            required
            :disabled="busy"
            data-autofocus
          />
        </div>
        <div class="field">
          <label for="login-password" class="field__label">Password</label>
          <input
            id="login-password"
            v-model="password"
            class="input"
            type="password"
            :autocomplete="mode === 'directory' ? 'current-password' : 'off'"
            required
            :disabled="busy"
          />
        </div>
        <p v-if="error" class="form-error" role="alert"><CircleAlert :size="16" aria-hidden="true" />{{ error }}</p>
        <BaseButton type="submit" variant="primary" block :disabled="busy">
          {{ busy ? 'Signing in…' : mode === 'directory' ? 'Sign in' : 'Use emergency access' }}
        </BaseButton>
      </form>

      <p class="login__switch">
        <button v-if="mode === 'directory'" type="button" class="link-button" @click="switchMode('break-glass')">
          Directory unavailable? Emergency access
        </button>
        <button v-else type="button" class="link-button" @click="switchMode('directory')">Back to directory sign-in</button>
      </p>
    </section>
  </main>
</template>

<style scoped>
.login {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: var(--c-navy);
}

.login__card {
  width: 100%;
  max-width: 380px;
  padding: 28px 28px 22px;
  border-radius: var(--radius-card);
  background: var(--c-surface);
  box-shadow: var(--shadow-pop);
  animation: fade-in 250ms var(--ease-out);
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 22px;
}

.brand__mark {
  width: 32px;
  height: 32px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  background: var(--c-blue);
  color: #fff;
  font-size: 12px;
  font-weight: 600;
}

.brand__name {
  font-weight: 600;
  letter-spacing: -0.01em;
}

.login__title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 21px;
  letter-spacing: -0.02em;
}

.login__title--danger {
  color: var(--c-danger-fg);
}

.login__intro {
  margin: 6px 0 20px;
  font-size: 13.5px;
  line-height: 1.5;
  color: var(--c-ink-muted);
}

.login__switch {
  margin: 18px 0 0;
  text-align: center;
}
</style>
