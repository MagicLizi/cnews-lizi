/**
 * 内容相关类型定义
 */
import type { Platform } from './api'

// 内容
export interface Content {
  id: number
  taskId: number
  platform: Platform
  contentId: string
  authorName: string
  title: string
  content: string
  url: string
  publishTime: string
  likeCount: number
  collectCount: number
  commentCount: number
  shareCount: number
  viewCount: number
  crawledAt: string
}

// 内容筛选参数
export interface ContentFilter {
  page: number
  page_size: number
  task_id?: number
  platform?: Platform
  keyword?: string
  start_date?: string
  end_date?: string
}

// 分页响应
export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}
