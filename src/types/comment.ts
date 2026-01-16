/**
 * 评论相关类型定义
 */

// 评论
export interface Comment {
  id: number
  contentId: number
  platform: string
  commentId: string
  parentCommentId: string | null
  userId: string | null
  nickname: string | null
  avatar: string | null
  commentText: string | null
  pictures: string[]
  createTime: string | null
  likeCount: number
  subCommentCount: number
  ipLocation: string | null
  crawledAt: string | null
}

// 分页响应
export interface PaginatedCommentResponse {
  items: Comment[]
  total: number
  page: number
  page_size: number
}
