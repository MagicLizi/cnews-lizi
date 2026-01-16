/**
 * 设置相关类型定义
 */

// 系统设置
export interface Settings {
  openrouter_api_key: string
  default_model: string
  max_content_per_task: number
  crawler_interval: number
}

// OpenRouter 模型
export interface OpenRouterModel {
  id: string
  name: string
  description: string
  pricing: {
    prompt: number
    completion: number
  }
  context_length: number
}

// 系统信息
export interface SystemInfo {
  version: string
  pythonVersion: string
  databaseSize: number
  contentCount: number
  taskCount: number
}
