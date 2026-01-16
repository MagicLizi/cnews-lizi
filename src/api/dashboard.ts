/**
 * 仪表盘 API
 */
import http from './http'
import type { SystemStats, Task } from '@/types/api'

/**
 * 获取系统统计数据
 */
export const getSystemStats = (): Promise<SystemStats> => {
  return http.get('/api/stats')
}

/**
 * 获取最近任务列表
 */
export const getRecentTasks = (): Promise<Task[]> => {
  return http.get('/api/tasks/recent')
}
