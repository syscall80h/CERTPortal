<script setup lang="ts">
import { Check, CircleAlert } from 'lucide-vue-next'
import { useToast } from '@/composables/useToast'

const { current } = useToast()
</script>

<template>
  <div class="toast-region" role="status" aria-live="polite">
    <Transition name="toast">
      <div v-if="current" :key="current.text" class="toast" :class="`toast--${current.tone}`">
        <span class="toast__icon" aria-hidden="true">
          <Check v-if="current.tone === 'success'" :size="12" :stroke-width="3" />
          <CircleAlert v-else :size="12" :stroke-width="3" />
        </span>
        <span class="toast__text">{{ current.text }}</span>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.toast-region {
  position: fixed;
  bottom: 22px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 60;
  pointer-events: none;
}

.toast {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 12px 18px;
  border-radius: 10px;
  background: var(--c-navy);
  color: #fff;
  box-shadow: var(--shadow-toast);
  white-space: nowrap;
}

.toast__icon {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.toast--success .toast__icon {
  background: oklch(0.78 0.15 150);
  color: oklch(0.25 0.06 150);
}

.toast--error .toast__icon {
  background: oklch(0.75 0.14 25);
  color: oklch(0.28 0.08 25);
}

.toast__text {
  font-size: 13px;
  font-weight: 500;
}

.toast-enter-active,
.toast-leave-active {
  transition:
    opacity 200ms var(--ease-out),
    transform 200ms var(--ease-out);
}

.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(6px);
}
</style>
