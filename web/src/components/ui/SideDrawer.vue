<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { X } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    open: boolean
    title: string
    /** Small line above the title, e.g. the case reference. */
    context?: string
    /** Blocks closing while a request runs. */
    busy?: boolean
    width?: number
  }>(),
  { context: '', busy: false, width: 460 },
)
const emit = defineEmits<{ close: [] }>()

const panel = ref<HTMLElement | null>(null)
let opener: HTMLElement | null = null

const FOCUSABLE =
  'button:not([disabled]), [href], input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'

watch(
  () => props.open,
  async (isOpen) => {
    if (isOpen) {
      opener = document.activeElement instanceof HTMLElement ? document.activeElement : null
      document.body.style.overflow = 'hidden'
      await nextTick()
      const first = panel.value?.querySelector<HTMLElement>('[data-autofocus], input, select, textarea')
      ;(first ?? panel.value)?.focus()
    } else {
      document.body.style.overflow = ''
      opener?.focus()
      opener = null
    }
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  if (props.open) document.body.style.overflow = ''
})

function requestClose(): void {
  if (!props.busy) emit('close')
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    event.preventDefault()
    requestClose()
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
    <div v-if="open" class="drawer-root" @keydown="onKeydown">
      <div class="drawer-backdrop" aria-hidden="true" @click="requestClose" />
      <div
        ref="panel"
        class="drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="drawer-title"
        tabindex="-1"
        :style="{ width: `${width}px` }"
      >
        <header class="drawer__header">
          <div class="drawer__titles">
            <p v-if="context" class="drawer__context mono">{{ context }}</p>
            <h2 id="drawer-title" class="drawer__title">{{ title }}</h2>
          </div>
          <button type="button" class="drawer__close" aria-label="Close panel" :disabled="busy" @click="requestClose">
            <X :size="16" aria-hidden="true" />
          </button>
        </header>

        <div class="drawer__body">
          <slot />
        </div>

        <footer v-if="$slots.footer" class="drawer__footer">
          <slot name="footer" />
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
  max-width: 94vw;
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

.drawer__footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding: 16px 20px;
  border-top: 1px solid var(--c-line-soft);
}
</style>
