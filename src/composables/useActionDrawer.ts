import { readonly, ref, shallowRef } from 'vue'
import type { ActionDrawerConfig } from '@/types/portal'
import { useToast } from './useToast'

export type DrawerPhase = 'idle' | 'loading' | 'done' | 'error'

const config = shallowRef<ActionDrawerConfig | null>(null)
const context = ref('')
const phase = ref<DrawerPhase>('idle')

/** The side drawer that confirms and runs a workflow action. One open at a time. */
export function useActionDrawer() {
  const toast = useToast()

  function open(next: ActionDrawerConfig, contextLabel = ''): void {
    config.value = next
    context.value = contextLabel
    phase.value = 'idle'
  }

  function close(): void {
    if (phase.value === 'loading') return
    config.value = null
  }

  async function submit(): Promise<void> {
    const current = config.value
    if (!current || phase.value === 'loading') return
    phase.value = 'loading'
    try {
      await current.run()
      phase.value = 'done'
      toast.show(current.toast)
    } catch {
      phase.value = 'error'
    }
  }

  return {
    config: readonly(config),
    context: readonly(context),
    phase: readonly(phase),
    open,
    close,
    submit,
  }
}
