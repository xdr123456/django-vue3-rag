import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useAppStore = defineStore('app', () => {
  const currentKb = ref(null)

  const setCurrentKb = (kb) => {
    currentKb.value = kb
  }

  return {
    currentKb,
    setCurrentKb
  }
})
