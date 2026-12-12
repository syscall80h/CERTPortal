<script setup lang="ts">
defineProps<{ rows?: number }>()
</script>

<template>
  <div class="skeleton" aria-busy="true" aria-label="Loading">
    <div class="skeleton__tiles">
      <span v-for="n in 4" :key="n" class="block block--tile" />
    </div>
    <div class="skeleton__panel">
      <span class="block block--heading" />
      <span v-for="n in rows ?? 6" :key="n" class="block block--row" />
    </div>
  </div>
</template>

<style scoped>
.skeleton {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.skeleton__tiles {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 14px;
}

.skeleton__panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 18px;
  background: var(--c-surface);
  border: 1px solid var(--c-line);
  border-radius: var(--radius-card);
}

.block {
  display: block;
  border-radius: 8px;
  background: linear-gradient(90deg, var(--c-line-soft), var(--c-blue-50), var(--c-line-soft));
  background-size: 200% 100%;
  animation: shimmer 1.4s linear infinite;
}

.block--tile {
  height: 112px;
  border-radius: var(--radius-card);
}

.block--heading {
  width: 30%;
  height: 18px;
}

.block--row {
  height: 40px;
}

@keyframes shimmer {
  from {
    background-position: 200% 0;
  }
  to {
    background-position: -200% 0;
  }
}
</style>
