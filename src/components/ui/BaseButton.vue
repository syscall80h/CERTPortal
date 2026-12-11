<script setup lang="ts">
withDefaults(
  defineProps<{
    variant?: 'primary' | 'secondary'
    size?: 'sm' | 'md'
    type?: 'button' | 'submit'
    block?: boolean
  }>(),
  { variant: 'secondary', size: 'md', type: 'button', block: false },
)
</script>

<template>
  <button :type="type" class="btn" :class="[`btn--${variant}`, `btn--${size}`, { 'btn--block': block }]">
    <slot />
  </button>
</template>

<style scoped>
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  border-radius: var(--radius);
  font-weight: 600;
  white-space: nowrap;
  transition:
    background-color 150ms var(--ease-out),
    border-color 150ms var(--ease-out),
    color 150ms var(--ease-out);
}

.btn--md {
  font-size: 13px;
  padding: 9px 14px;
}

.btn--sm {
  font-size: 12.5px;
  padding: 6px 11px;
  border-radius: 8px;
}

.btn--block {
  width: 100%;
}

.btn--primary {
  border: 1px solid var(--c-blue);
  background: var(--c-blue);
  color: #fff;
}

.btn--primary:hover:not(:disabled) {
  background: var(--c-blue-hover);
  border-color: var(--c-blue-hover);
}

.btn--secondary {
  border: 1px solid var(--c-line);
  background: var(--c-surface);
  color: var(--c-ink);
}

.btn--secondary:hover:not(:disabled) {
  border-color: var(--c-blue);
  color: var(--c-blue);
}
</style>
