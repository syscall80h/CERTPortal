<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { Check, CircleAlert, X } from 'lucide-vue-next'
import { useActionDrawer } from '@/composables/useActionDrawer'
import BaseButton from './BaseButton.vue'

const { config, context, phase, close, submit } = useActionDrawer()

const panel = ref<HTMLElement | null>(null)
let opener: HTMLElement | null = null

const FOCUSABLE = 'button:not([disabled]), [href], input, textarea, select, [tabindex]:not([tabindex="-1"])'

watch(
  () => config.value,
  async (current, previous) => {
    if (current && !previous) {
      opener = document.activeElement instanceof HTMLElement ? document.activeElement : null
      document.body.style.overflow = 'hidden'
      await nextTick()
      panel.value?.focus()
    } else if (!current && previous) {
      document.body.style.overflow = ''
      opener?.focus()
      opener = null
    }
  },
)

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    event.preventDefault()
    close()
    return
  }
  if (event.key !== 'Tab' || !panel.value) return
  const focusable = Array.from(panel.value.querySelectorAll<HTMLElement>(FOCUSABLE))
  if (focusable.length === 0) return
  const first = focusable[0]!
  const last = focusable[focusable.length - 1]!
  if (event.shiftKey && (document.activeElement === first || document.activeElement === panel.value)) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first.focus()
  }
}
</script>

<template>
  <Teleport to="body">
    <div v-if="config" class="drawer-root" @keydown="onKeydown">
      <div class="drawer-backdrop" aria-hidden="true" @click="close" />
      <div
        ref="panel"
        class="drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="drawer-title"
        tabindex="-1"
      >
        <header class="drawer__header">
          <div class="drawer__titles">
            <p v-if="context" class="drawer__context mono">{{ context }}</p>
            <h2 id="drawer-title" class="drawer__title">{{ config.title }}</h2>
          </div>
          <button
            type="button"
            class="drawer__close"
            aria-label="Close panel"
            :disabled="phase === 'loading'"
            @click="close"
          >
            <X :size="16" aria-hidden="true" />
          </button>
        </header>

        <div class="drawer__body">
          <div v-if="phase === 'idle'" class="drawer__form">
            <p class="drawer__intro">{{ config.body }}</p>
            <dl class="drawer__fields">
              <div v-for="field in config.fields" :key="field.label" class="field">
                <dt class="field__label">{{ field.label }}</dt>
                <dd class="field__box">
                  <span>{{ field.value }}</span>
                  <span class="field__hint mono">{{ field.hint }}</span>
                </dd>
              </div>
            </dl>
            <div v-if="config.hasNote" class="field">
              <label for="drawer-note" class="field__label">Note</label>
              <textarea id="drawer-note" class="field__note" placeholder="Context shared with the client…" />
            </div>
          </div>

          <div v-else-if="phase === 'loading'" class="drawer__state" aria-live="polite">
            <span class="spinner" aria-hidden="true" />
            <p class="drawer__state-title">{{ config.loadingLabel }}</p>
            <p class="drawer__state-body">Keep this panel open.</p>
          </div>

          <div v-else-if="phase === 'done'" class="drawer__state" aria-live="polite">
            <span class="state-icon state-icon--success" aria-hidden="true"><Check :size="18" :stroke-width="3" /></span>
            <p class="drawer__state-title">{{ config.doneTitle }}</p>
            <p class="drawer__state-body">{{ config.doneBody }}</p>
          </div>

          <div v-else class="drawer__state" role="alert">
            <span class="state-icon state-icon--error" aria-hidden="true"><CircleAlert :size="18" :stroke-width="2.5" /></span>
            <p class="drawer__state-title">The action did not complete</p>
            <p class="drawer__state-body">Nothing was changed. Check the connection to the source systems, then try again.</p>
          </div>
        </div>

        <footer class="drawer__footer">
          <BaseButton :disabled="phase === 'loading'" @click="close">
            {{ phase === 'done' ? 'Close' : 'Cancel' }}
          </BaseButton>
          <BaseButton v-if="phase === 'idle'" variant="primary" @click="submit">{{ config.submitLabel }}</BaseButton>
          <BaseButton v-else-if="phase === 'error'" variant="primary" @click="submit">Try again</BaseButton>
        </footer>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.drawer-root {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: flex;
  justify-content: flex-end;
}

.drawer-backdrop {
  position: absolute;
  inset: 0;
  background: rgb(0 0 60 / 0.34);
  animation: fade-in 180ms var(--ease-out);
}

.drawer {
  position: relative;
  width: 460px;
  max-width: 92vw;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--c-surface);
  border-left: 1px solid var(--c-line);
  box-shadow: var(--shadow-drawer);
  animation: slide-in 220ms var(--ease-out);
  outline: none;
}

.drawer__header {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 18px 20px;
  border-bottom: 1px solid var(--c-line-soft);
}

.drawer__titles {
  flex: 1;
  min-width: 0;
}

.drawer__context {
  margin: 0;
  font-size: 11px;
  color: var(--c-ink-subtle);
}

.drawer__title {
  margin-top: 3px;
  font-size: 17px;
  letter-spacing: -0.02em;
}

.drawer__close {
  width: 30px;
  height: 30px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--c-line);
  border-radius: 8px;
  background: var(--c-surface);
  color: var(--c-ink-muted);
}

.drawer__close:hover:not(:disabled) {
  border-color: var(--c-blue);
  color: var(--c-blue);
}

.drawer__body {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.drawer__form,
.drawer__fields {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.drawer__fields {
  margin: 0;
}

.drawer__intro {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.55;
  color: var(--c-ink-muted);
}

.field__label {
  display: block;
  margin-bottom: 6px;
  font-size: 11.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--c-ink-subtle);
}

.field__box {
  margin: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--c-line);
  border-radius: var(--radius);
  background: var(--c-surface-sunken);
  font-size: 13.5px;
}

.field__hint {
  font-size: 11px;
  color: var(--c-ink-subtle);
  white-space: nowrap;
}

.field__note {
  width: 100%;
  min-height: 92px;
  padding: 11px 12px;
  border: 1px solid var(--c-line);
  border-radius: var(--radius);
  font-size: 13.5px;
  resize: vertical;
}

.field__note:focus-visible {
  outline: 2px solid var(--c-blue);
  outline-offset: 0;
  border-color: var(--c-blue);
}

.drawer__state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 64px 10px;
  text-align: center;
}

.drawer__state-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
}

.drawer__state-body {
  margin: 0;
  max-width: 300px;
  font-size: 13px;
  color: var(--c-ink-subtle);
}

.spinner {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 3px solid var(--c-blue-100);
  border-top-color: var(--c-blue);
  animation: spin 0.8s linear infinite;
}

.state-icon {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.state-icon--success {
  background: var(--c-success-bg);
  color: var(--c-success-fg);
}

.state-icon--error {
  background: var(--c-danger-bg);
  color: var(--c-danger-fg);
}

.drawer__footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding: 16px 20px;
  border-top: 1px solid var(--c-line-soft);
}
</style>
