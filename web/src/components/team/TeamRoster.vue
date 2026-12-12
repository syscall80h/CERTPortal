<script setup lang="ts">
import type { TeamMember } from '@/types/portal'
import PersonAvatar from '@/components/ui/PersonAvatar.vue'

withDefaults(defineProps<{ members: TeamMember[]; size?: 'compact' | 'comfortable' }>(), { size: 'compact' })
</script>

<template>
  <ul class="roster" :class="`roster--${size}`">
    <li v-for="member in members" :key="member.name" class="member">
      <PersonAvatar :name="member.name" shape="square" :accent="member.accent" :size="size === 'compact' ? 28 : 34" />
      <div class="member__text">
        <p class="member__name">{{ member.name }}</p>
        <p class="member__role">{{ member.role }}</p>
      </div>
      <span class="member__load mono" :class="{ 'member__load--on-call': member.loadTone === 'on-call' }">
        {{ member.load }}
      </span>
    </li>
  </ul>
</template>

<style scoped>
.roster {
  margin: 0;
  padding: 0;
  list-style: none;
}

.member {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 0;
  border-bottom: 1px solid var(--c-line-soft);
}

.member:last-child {
  border-bottom: none;
}

.roster--comfortable .member {
  gap: 12px;
  padding: 12px 0;
}

.member__text {
  flex: 1;
  min-width: 0;
}

.member__text p {
  margin: 0;
}

.member__name {
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.roster--comfortable .member__name {
  font-size: 13.5px;
}

.member__role {
  font-size: 11.5px;
  color: var(--c-ink-subtle);
}

.member__load {
  font-size: 11px;
  font-weight: 500;
  color: var(--c-ink-muted);
}

.roster--comfortable .member__load {
  font-size: 12px;
}

.member__load--on-call {
  color: var(--c-warn-fg);
}
</style>
