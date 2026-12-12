<script setup lang="ts">
import { computed } from 'vue'
import { Check } from 'lucide-vue-next'
import type { Incident } from '@/types/portal'
import { ANALYSIS_STEP_INDEX, ANALYSIS_TASKS, PROCESS_STEPS } from '@/domain/incident'
import PanelCard from '@/components/ui/PanelCard.vue'

type StepState = 'done' | 'current' | 'todo'

const props = defineProps<{ incident: Incident }>()

function state(index: number, currentIndex: number): StepState {
  if (index < currentIndex) return 'done'
  if (index === currentIndex) return 'current'
  return 'todo'
}

const steps = computed(() =>
  PROCESS_STEPS.map((label, index) => {
    const stepState = state(index, props.incident.stepIndex)
    return {
      label,
      number: index + 1,
      state: stepState,
      meta: stepState === 'done' ? 'Done' : stepState === 'current' ? props.incident.lead ? `In progress · ${props.incident.lead.name}` : 'In progress' : 'To do',
      tasks:
        index === ANALYSIS_STEP_INDEX
          ? ANALYSIS_TASKS.map((task, taskIndex) => ({
              label: task,
              state: state(taskIndex, props.incident.analysisTaskIndex),
            }))
          : [],
    }
  }),
)

const percent = computed(() => Math.round(((props.incident.stepIndex + 1) / PROCESS_STEPS.length) * 100))

const TASK_STATE_LABELS: Record<StepState, string> = { done: 'done', current: 'in progress', todo: 'to do' }
</script>

<template>
  <PanelCard
    title="Process status"
    :meta="`step ${incident.stepIndex + 1}/${PROCESS_STEPS.length} · ${percent}% complete`"
  >
    <div
      class="progress"
      role="progressbar"
      :aria-valuenow="percent"
      aria-valuemin="0"
      aria-valuemax="100"
      aria-label="Process progress"
    >
      <div class="progress__fill" :style="{ width: `${percent}%` }" />
    </div>

    <ol class="steps">
      <li v-for="step in steps" :key="step.label" class="step" :class="`step--${step.state}`">
        <div class="step__head">
          <span class="step__mark mono" aria-hidden="true">
            <Check v-if="step.state === 'done'" :size="11" :stroke-width="3" />
            <span v-else-if="step.state === 'current'" class="step__pip" />
            <template v-else>{{ step.number }}</template>
          </span>
          <span class="step__label">{{ step.label }}</span>
        </div>
        <p class="step__meta">{{ step.meta }}</p>
        <ul v-if="step.tasks.length" class="tasks">
          <li v-for="task in step.tasks" :key="task.label" class="task" :class="`task--${task.state}`">
            <span class="task__mark mono" aria-hidden="true">{{
              task.state === 'done' ? '✓' : task.state === 'current' ? '◆' : '○'
            }}</span>
            {{ task.label }}
            <span class="visually-hidden">({{ TASK_STATE_LABELS[task.state] }})</span>
          </li>
        </ul>
      </li>
    </ol>
  </PanelCard>
</template>

<style scoped>
.progress {
  height: 6px;
  margin-top: 2px;
  border-radius: 4px;
  background: var(--c-blue-100);
  overflow: hidden;
}

.progress__fill {
  height: 100%;
  border-radius: 4px;
  background: var(--c-blue);
  transition: width 350ms var(--ease-out);
}

.steps {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 10px;
  margin: 16px 0 0;
  padding: 0;
  list-style: none;
}

.step {
  padding: 12px;
  border: 1px solid var(--c-line-soft);
  border-radius: 10px;
  background: var(--c-surface);
}

.step--current {
  border-color: var(--c-blue-300);
  background: var(--c-blue-50);
}

.step--done {
  background: var(--c-success-soft);
}

.step__head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step__mark {
  width: 18px;
  height: 18px;
  flex: 0 0 18px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  font-size: 10px;
  font-weight: 700;
  background: var(--c-line-soft);
  color: var(--c-ink-muted);
}

.step--current .step__mark {
  background: var(--c-blue);
  color: #fff;
}

.step--done .step__mark {
  background: var(--c-success);
  color: #fff;
}

.step__pip {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}

.step__label {
  font-size: 13px;
  font-weight: 600;
  color: var(--c-ink-muted);
}

.step--current .step__label {
  color: var(--c-blue);
}

.step--done .step__label {
  color: var(--c-success-fg);
}

.step__meta {
  margin: 6px 0 0;
  font-size: 11.5px;
  color: var(--c-ink-subtle);
}

.tasks {
  display: flex;
  flex-direction: column;
  gap: 5px;
  margin: 9px 0 0;
  padding: 9px 0 0;
  border-top: 1px dashed var(--c-line);
  list-style: none;
}

.task {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  color: var(--c-ink-subtle);
}

.task--done { color: var(--c-success-fg); }
.task--current { color: var(--c-blue); font-weight: 500; }

.task__mark {
  font-size: 10px;
}
</style>
