<script setup lang="ts">
import { FileX2 } from 'lucide-vue-next'
import type { CaseDocument } from '@/types/portal'
import { DOCUMENT_STATES } from '@/domain/document'
import SoftTag from '@/components/ui/SoftTag.vue'
import EmptyState from '@/components/ui/EmptyState.vue'

withDefaults(defineProps<{ documents: CaseDocument[]; showCase?: boolean; caption: string }>(), { showCase: false })
</script>

<template>
  <table v-if="documents.length" class="data-table documents" :class="{ 'documents--with-case': showCase }">
    <caption class="visually-hidden">{{ caption }}</caption>
    <thead>
      <tr>
        <th scope="col" class="col-name">Document</th>
        <th v-if="showCase" scope="col" class="col-case">Case</th>
        <th scope="col" class="col-author">Author</th>
        <th scope="col" class="col-state">Status</th>
        <th scope="col" class="col-open"><span class="visually-hidden">Actions</span></th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="document in documents" :key="document.id">
        <td>
          <div class="doc__name">{{ document.name }}</div>
          <div class="doc__meta mono">{{ document.kind }} · {{ document.size }}</div>
        </td>
        <td v-if="showCase">
          <RouterLink :to="{ name: 'incident', params: { id: document.caseId } }" class="doc__case mono">
            {{ document.caseId }}
          </RouterLink>
        </td>
        <td class="doc__author">{{ document.author }}</td>
        <td>
          <SoftTag :tone="DOCUMENT_STATES[document.state].tone">{{ DOCUMENT_STATES[document.state].label }}</SoftTag>
        </td>
        <td class="doc__open">
          <a href="#" class="doc__link" :aria-label="`Open ${document.name}`" @click.prevent>Open</a>
        </td>
      </tr>
    </tbody>
  </table>
  <EmptyState
    v-else
    :icon="FileX2"
    title="No documents yet"
    description="Generated reports, action plans and exports appear here."
  />
</template>

<style scoped>
.documents {
  min-width: 640px;
}

.documents--with-case {
  min-width: 800px;
}

.col-name { width: 42%; }
.col-case { width: 16%; }
.col-author { width: 20%; }
.col-state { width: 18%; }
.col-open { width: 12%; }

.doc__name {
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.doc__meta {
  font-size: 11px;
  color: var(--c-ink-subtle);
}

.doc__case {
  font-size: 12px;
}

.doc__author {
  color: var(--c-ink-muted);
}

.doc__open {
  text-align: right;
}

.doc__link {
  font-weight: 600;
}
</style>
