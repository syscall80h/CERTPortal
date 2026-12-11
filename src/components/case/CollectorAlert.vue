<script setup lang="ts">
import { computed } from 'vue'
import type { CollectorStatus } from '@/types/portal'
import { minutesSince } from '@/domain/format'
import { useNow } from '@/composables/useNow'

const props = defineProps<{ collector: CollectorStatus }>()
const now = useNow()

const offlineFor = computed(() => minutesSince(props.collector.lastSeenAt, now.value))
</script>

<template>
  <div class="alert" role="alert">
    <span class="alert__dot" aria-hidden="true" />
    <p class="alert__title">Collector machine (Velociraptor) offline for {{ offlineFor }} min</p>
    <p class="alert__body">Queued MFT collections are paused.</p>
    <a href="#" class="alert__link" @click.prevent>Open the collector</a>
  </div>
</template>

<style scoped>
.alert {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 12px;
  padding: 11px 15px;
  border: 1px solid var(--c-danger-line);
  border-radius: 10px;
  background: var(--c-danger-bg);
}

.alert__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--c-danger);
}

.alert__title,
.alert__body {
  margin: 0;
}

.alert__title {
  font-size: 13px;
  font-weight: 600;
  color: var(--c-danger-fg);
}

.alert__body {
  font-size: 12.5px;
  color: var(--c-danger-fg);
}

.alert__link {
  margin-left: auto;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--c-danger-fg);
}
</style>
