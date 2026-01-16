/**
 * 系统设置状态管理
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
  getSettings,
  updateSettings,
  getOpenRouterModels,
  testOpenRouterKey,
  getSystemInfo,
  clearAllData
} from '@/api/settings'
import type { Settings, OpenRouterModel, SystemInfo } from '@/types/settings'

export const useSettingsStore = defineStore('settings', () => {
  // 状态
  const settings = ref<Settings>({
    openrouter_api_key: '',
    default_model: '',
    max_content_per_task: 100,
    crawler_interval: 2
  })
  const models = ref<OpenRouterModel[]>([])
  const systemInfo = ref<SystemInfo | null>(null)
  const loading = ref(false)
  const modelsLoading = ref(false)

  // 计算属性
  const hasApiKey = computed(() => !!settings.value.openrouter_api_key)

  const currentModel = computed(() => {
    if (!settings.value.default_model) return null
    return models.value.find(m => m.id === settings.value.default_model)
  })

  // 获取设置
  async function fetchSettings() {
    loading.value = true
    try {
      const res = await getSettings()
      settings.value = res
    } finally {
      loading.value = false
    }
  }

  // 更新设置
  async function saveSettings(data: Partial<Settings>) {
    loading.value = true
    try {
      await updateSettings(data)
      // 更新本地状态
      settings.value = { ...settings.value, ...data }
    } finally {
      loading.value = false
    }
  }

  // 获取模型列表
  async function fetchModels(apiKey?: string) {
    const key = apiKey || settings.value.openrouter_api_key
    if (!key) return

    modelsLoading.value = true
    try {
      const res = await getOpenRouterModels(key)
      models.value = res.models
    } finally {
      modelsLoading.value = false
    }
  }

  // 测试 API Key
  async function testApiKey(apiKey: string): Promise<{ valid: boolean; error?: string }> {
    try {
      return await testOpenRouterKey(apiKey)
    } catch (error) {
      return { valid: false, error: String(error) }
    }
  }

  // 获取系统信息
  async function fetchSystemInfo() {
    try {
      systemInfo.value = await getSystemInfo()
    } catch (error) {
      console.error('获取系统信息失败:', error)
    }
  }

  // 清空所有数据
  async function clearData() {
    await clearAllData()
    await fetchSystemInfo()
  }

  // 重置状态
  function reset() {
    settings.value = {
      openrouter_api_key: '',
      default_model: '',
      max_content_per_task: 100,
      crawler_interval: 2
    }
    models.value = []
    systemInfo.value = null
  }

  return {
    // 状态
    settings,
    models,
    systemInfo,
    loading,
    modelsLoading,

    // 计算属性
    hasApiKey,
    currentModel,

    // 方法
    fetchSettings,
    saveSettings,
    fetchModels,
    testApiKey,
    fetchSystemInfo,
    clearData,
    reset
  }
})
