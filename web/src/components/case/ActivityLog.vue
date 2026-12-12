<script setup lang="ts">
import type { ActivityEntry } from '@/types/portal'
import { formatDayTime } from '@/domain/format'
import PanelCard from '@/components/ui/PanelCard.vue'

defineProps<{ entries: ActivityEntry[] }>()
</script>

<template>
  <PanelCard title="Activity log">
    <ol v-if="entries.length" class="log">
      <li v-for="entry in entries" :key="entry.id" class="entry">
        <time class="entry__time mono" :datetime="entry.at">{{ formatDayTime(entry.at) }}</time>
        <span class="entry__rail" aria-hidden="true">
          <span class="entry__dot" :class="`entry__dot--${entry.tone}`" />
          <span class="entry__line" />
        </span>
        <div>
          <p class="entry__title">{{ entry.title }}</p>
          <p class="entry__body">{{ entry.body }} <span class="entry__actor">— {{ entry.actorLabel }}</span></p>
        </div>
      </li>
    </ol>
    <p v-else class="entry__body">No activity yet.</p>
  </PanelCard>
</template>

<style scoped>
.log {
  margin: 0;
  padding: 0;
  list-style: none;
}

.entry {
  display: grid;
  grid-template-columns: 104px 18px minmax(0, 1fr);
  gap: 12px;
  align-items: start;
  padding-bottom: 16px;
}

.entry:last-child {
  padding-bottom: 0;
}

.entry__time {
  padding-top: 1px;
  white-space: nowrap;
  font-size: 11.5px;
  text-align: right;
  color: var(--c-ink-subtle);
}

.entry__rail {
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
}

.entry__dot {
  width: 9px;
  height: 9px;
  margin-top: 5px;
  border-radius: 50%;
}

.entry__dot--danger { background: var(--c-danger); }
.entry__dot--success { background: var(--c-success); }
.entry__dot--warn { background: var(--c-warn); }
.entry__dot--info { background: var(--c-blue); }

.entry__line {
  flex: 1;
  width: 1px;
  min-height: 18px;
  margin-top: 4px;
  background: var(--c-line);
}

.entry:last-child .entry__line {
  display: none;
}

.entry__title,
.entry__body {
  margin: 0;
}

.entry__title {
  font-size: 13px;
  font-weight: 600;
}

.entry__body {
  margin-top: 2px;
  font-size: 12.5px;
  color: var(--c-ink-muted);
}
.entry__actor {
  color: var(--c-ink-subtle);
}
</style>
