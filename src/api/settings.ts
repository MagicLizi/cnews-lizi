/**
 * 系统设置 API
 */
import http from './http'
import type { Settings, OpenRouterModel, SystemInfo } from '@/types/settings'

/**
 * 获取所有设置
 */
export const getSettings = (): Promise<Settings> => {
  return http.get('/api/settings')
}

/**
 * 更新设置
 */
export const updateSettings = (data: Partial<Settings>): Promise<void> => {
  return http.put('/api/settings', data)
}

/**
 * 获取 OpenRouter 模型列表
 */
export const getOpenRouterModels = (apiKey: string): Promise<{ models: OpenRouterModel[] }> => {
  return http.get('/api/openrouter/models', {
    headers: { 'X-OpenRouter-Key': apiKey }
  })
}

/**
 * 测试 OpenRouter API Key
 */
export const testOpenRouterKey = (apiKey: string): Promise<{ valid: boolean; error?: string }> => {
  return http.post('/api/openrouter/test', { api_key: apiKey })
}

/**
 * 获取系统信息
 */
export const getSystemInfo = (): Promise<SystemInfo> => {
  return http.get('/api/system/info')
}

/**
 * 清空所有数据
 */
export const clearAllData = (): Promise<void> => {
  return http.delete('/api/system/data')
}
