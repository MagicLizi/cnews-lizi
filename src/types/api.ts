/**
 * 通用 API 类型定义
 */

// API 响应基础结构
export interface ApiResponse<T = any> {
  code: number
  message: string
  data?: T
}

// 分页参数
export interface PaginationParams {
  page: number
  page_size: number
}

// 分页响应
export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

// 系统统计数据
export interface SystemStats {
  taskCount: number
  contentCount: number
  accountCount: number
  todayCount: number
}

// 平台类型
export type Platform = 'weibo' | 'xiaohongshu' | 'douyin' | 'kuaishou' | 'bilibili'

// 任务状态
export type TaskStatus = 'stopped' | 'running' | 'paused'

// 任务类型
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
