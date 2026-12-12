import { ref } from 'vue'
import { errorMessage } from '@/services/http'

/** Busy flag and error message around one async form submission. */
export function useSubmit() {
  const busy = ref(false)
  const error = ref<string | null>(null)

  async function run<T>(action: () => Promise<T>): Promise<T | undefined> {
    if (busy.value) return undefined
    busy.value = true
    error.value = null
    try {
      return await action()
    } catch (failure) {
      error.value = errorMessage(failure)
      return undefined
    } finally {
      busy.value = false
    }
  }

  function reset(): void {
    error.value = null
  }

  return { busy, error, run, reset }
}
