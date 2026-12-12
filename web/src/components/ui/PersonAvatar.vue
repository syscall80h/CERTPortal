<script setup lang="ts">
import { computed } from 'vue'
import type { AvatarColor } from '@/types/portal'
import { initials } from '@/domain/incident'

const props = withDefaults(
  defineProps<{
    name: string
    size?: number
    shape?: 'circle' | 'square'
    accent?: AvatarColor | 'lead'
  }>(),
  { size: 26, shape: 'circle', accent: 'lead' },
)

const style = computed(() => ({
  width: `${props.size}px`,
  height: `${props.size}px`,
  flexBasis: `${props.size}px`,
  fontSize: `${Math.round(props.size * 0.38)}px`,
}))
</script>

<template>
  <span class="avatar" :class="[`avatar--${shape}`, `avatar--${accent}`]" :style="style" aria-hidden="true">
    {{ initials(name) }}
  </span>
</template>

<style scoped>
.avatar {
  flex-shrink: 0;
  flex-grow: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  letter-spacing: 0.01em;
}

.avatar--circle { border-radius: 50%; }
.avatar--square { border-radius: 30%; }

.avatar--lead { background: var(--c-blue-100); color: var(--c-blue); }
.avatar--blue { background: var(--c-blue-200); color: var(--c-blue); }
.avatar--purple { background: var(--c-pending-bg); color: var(--c-pending-fg); }
.avatar--amber { background: var(--c-warn-bg); color: var(--c-warn-fg); }
.avatar--teal { background: var(--c-cleaning-bg); color: var(--c-cleaning-fg); }
.avatar--neutral { background: var(--c-billing-bg); color: var(--c-billing-fg); }
.avatar--green { background: var(--c-success-bg); color: var(--c-success-fg); }
.avatar--red { background: var(--c-danger-bg); color: var(--c-danger-fg); }
</style>
