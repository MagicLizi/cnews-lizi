/**
 * 任务管理 API
 */
import http from './http'
import type { Task, TaskForm, PaginatedResponse, PaginationParams } from '@/types/task'

/**
 * 获取任务列表
 */
export const getTasks = (params: PaginationParams): Promise<PaginatedResponse<Task>> => {
  return http.get('/api/tasks', { params })
}

/**
 * 获取任务详情
 */
export const getTask = (id: number): Promise<Task> => {
  return http.get(`/api/tasks/${id}`)
}

/**
 * 创建任务
 */
export const createTask = (data: TaskForm): Promise<Task> => {
  return http.post('/api/tasks', data)
}

/**
 * 更新任务
 */
export const updateTask = (id: number, data: TaskForm): Promise<Task> => {
  return http.put(`/api/tasks/${id}`, data)
}

/**
 * 删除任务
 */
export const deleteTaskApi = (id: number): Promise<void> => {
  return http.delete(`/api/tasks/${id}`)
}

/**
 * 执行任务
 */
export const runTaskApi = (id: number): Promise<void> => {
  return http.post(`/api/tasks/${id}/run`)
}

/**
 * 停止任务
 */
export const stopTaskApi = (id: number): Promise<void> => {
  return http.post(`/api/tasks/${id}/stop`)
}
