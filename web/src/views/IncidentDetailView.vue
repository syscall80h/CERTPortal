<script setup lang="ts">
import CaseDetail from '@/components/case/CaseDetail.vue'

defineProps<{ id: number }>()
</script>

<template>
  <CaseDetail :id="id" :key="id" />
</template>
