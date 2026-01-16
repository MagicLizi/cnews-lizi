/**
 * 任务相关类型定义
 */
import type { Platform, TaskStatus } from './api'

// 任务
export interface Task {
  id: number
  name: string
  keywords: string[]
  platforms: Platform[]
  status: TaskStatus
  createdAt: string
  updatedAt: string
  lastRunAt: string | null
}

// 任务表单
export interface TaskForm {
  name: string
  keywords: string[]
  platforms: Platform[]
}

// 分页参数
export interface PaginationParams {
  page: number
  page_size: number
  status?: TaskStatus
}

// 分页响应
export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}
