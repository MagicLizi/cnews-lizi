/**
 * 评论数据 API
 */
import http from './http'
import type { PaginatedCommentResponse } from '@/types/comment'

/**
 * 获取内容的评论列表
 */
export const getComments = (params: {
  content_id: number
  page?: number
  page_size?: number
}): Promise<PaginatedCommentResponse> => {
  return http.get('/api/comments', { params })
}

/**
 * 获取内容的评论总数
 */
export const getCommentCount = (contentId: number): Promise<number> => {
  return http.get('/api/comments/count', { params: { content_id: contentId } })
}
