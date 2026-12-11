<script setup lang="ts">
defineProps<{
  title?: string
  /** Short secondary text shown after the title, e.g. a count or period. */
  meta?: string
  /** Line under the title. */
  description?: string
  /** Header gets its own bordered strip and the body has no padding (for tables). */
  flush?: boolean
  headingLevel?: 'h2' | 'h3'
}>()
</script>

<template>
  <section class="panel" :class="{ 'panel--flush': flush }">
    <header v-if="title || $slots.actions" class="panel__header">
      <div class="panel__titles">
        <div class="panel__title-row">
          <component :is="headingLevel ?? 'h2'" v-if="title" class="panel__title">{{ title }}</component>
          <span v-if="meta" class="panel__meta mono">{{ meta }}</span>
          <slot name="badge" />
        </div>
        <p v-if="description" class="panel__description">{{ description }}</p>
      </div>
      <div v-if="$slots.actions" class="panel__actions">
        <slot name="actions" />
      </div>
    </header>
    <div class="panel__body">
      <slot />
    </div>
  </section>
</template>

<style scoped>
.panel {
  background: var(--c-surface);
  border: 1px solid var(--c-line);
  border-radius: var(--radius-card);
  min-width: 0;
}

.panel__header {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 16px 18px 0;
}

.panel--flush .panel__header {
  align-items: center;
  padding: 15px 18px;
  border-bottom: 1px solid var(--c-line-soft);
}

.panel__titles {
  min-width: 0;
  flex: 1;
}

.panel__title-row {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
}

.panel__title {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: -0.01em;
}

.panel__meta {
  font-size: 11px;
  color: var(--c-ink-subtle);
}

.panel__description {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--c-ink-subtle);
}

.panel__actions {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.panel__body {
  padding: 14px 18px 16px;
}

.panel--flush .panel__body {
  padding: 0;
  overflow-x: auto;
}
</style>
