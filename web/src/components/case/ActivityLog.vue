<script setup lang="ts">
import type { ActivityEntry } from '@/types/portal'
import PanelCard from '@/components/ui/PanelCard.vue'

defineProps<{ entries: ActivityEntry[] }>()
</script>

<template>
  <PanelCard title="Activity log">
    <ol class="log">
      <li v-for="(entry, index) in entries" :key="index" class="entry">
        <time class="entry__time mono">{{ entry.time }}</time>
        <span class="entry__rail" aria-hidden="true">
          <span class="entry__dot" :class="`entry__dot--${entry.tone}`" />
          <span class="entry__line" />
        </span>
        <div>
          <p class="entry__title">{{ entry.title }}</p>
          <p class="entry__body">{{ entry.body }}</p>
        </div>
      </li>
    </ol>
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
  grid-template-columns: 88px 18px minmax(0, 1fr);
  gap: 12px;
  align-items: start;
  padding-bottom: 16px;
}

.entry:last-child {
  padding-bottom: 0;
}

.entry__time {
  padding-top: 1px;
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
</style>
