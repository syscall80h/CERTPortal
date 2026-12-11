import { readonly, ref } from 'vue'

export type ToastTone = 'success' | 'error'

export interface ToastMessage {
  text: string
  tone: ToastTone
}

const current = ref<ToastMessage | null>(null)
let timer: ReturnType<typeof setTimeout> | undefined

const TOAST_DURATION_MS = 3200

/** One app-wide toast; a new message replaces the current one. */
export function useToast() {
  function show(text: string, tone: ToastTone = 'success'): void {
    current.value = { text, tone }
    clearTimeout(timer)
    timer = setTimeout(() => (current.value = null), TOAST_DURATION_MS)
  }

  return { current: readonly(current), show }
}
