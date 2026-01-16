/**
 * 内容数据 API
 */
import http from './http'
import type { Content, ContentFilter, PaginatedResponse } from '@/types/content'

/**
 * 获取内容列表
 */
export const getContents = (params: ContentFilter): Promise<PaginatedResponse<Content>> => {
  return http.get('/api/contents', { params })
}

/**
 * 获取内容详情
 */
export const getContent = (id: number): Promise<Content> => {
  return http.get(`/api/contents/${id}`)
}

/**
 * 删除内容
 */
export const deleteContent = (id: number): Promise<void> => {
  return http.delete(`/api/contents/${id}`)
}

/**
 * 导出内容数据
 */
export const exportContents = async (params: {
  task_id?: number
  platform?: string
  format?: 'json' | 'csv'
}): Promise<void> => {
  const response = await http.get('/api/contents/export', {
    params,
    responseType: 'blob'
  })

  // 创建下载链接
  const blob = new Blob([response as unknown as BlobPart])
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `contents_export_${Date.now()}.${params.format || 'csv'}`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  window.URL.revokeObjectURL(url)
}
