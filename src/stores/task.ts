/**
 * 任务状态管理
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getTasks, createTask, updateTask, deleteTaskApi, runTaskApi, stopTaskApi } from '@/api/task'
import type { Task, TaskForm, PaginatedResponse } from '@/types/task'

export const useTaskStore = defineStore('task', () => {
  // 状态
  const tasks = ref<Task[]>([])
  const currentTask = ref<Task | null>(null)
  const loading = ref(false)
  const total = ref(0)
  const page = ref(1)
  const pageSize = ref(10)

  // 计算属性
  const runningTasks = computed(() => tasks.value.filter(t => t.status === 'running'))
  const stoppedTasks = computed(() => tasks.value.filter(t => t.status === 'stopped'))

  // 获取任务列表
  async function fetchTasks(params?: { page?: number; page_size?: number; status?: string }) {
    loading.value = true
    try {
      const res = await getTasks({
        page: params?.page || page.value,
        page_size: params?.page_size || pageSize.value,
        status: params?.status
      })
      tasks.value = res.items
      total.value = res.total
      page.value = res.page
      pageSize.value = res.page_size
    } finally {
      loading.value = false
    }
  }

  // 创建任务
  async function addTask(data: TaskForm): Promise<Task> {
    const task = await createTask(data)
    await fetchTasks()
    return task
  }

  // 更新任务
  async function editTask(id: number, data: TaskForm): Promise<Task> {
    const task = await updateTask(id, data)
    await fetchTasks()
    return task
  }

  // 删除任务
  async function removeTask(id: number): Promise<void> {
    await deleteTaskApi(id)
    await fetchTasks()
  }

  // 执行任务
  async function runTask(id: number): Promise<void> {
    await runTaskApi(id)
    // 更新本地状态
    const task = tasks.value.find(t => t.id === id)
    if (task) {
      task.status = 'running'
    }
  }

  // 停止任务
  async function stopTask(id: number): Promise<void> {
    await stopTaskApi(id)
    // 更新本地状态
    const task = tasks.value.find(t => t.id === id)
    if (task) {
      task.status = 'stopped'
    }
  }

  // 设置当前任务
  function setCurrentTask(task: Task | null) {
    currentTask.value = task
  }

  // 重置状态
  function reset() {
    tasks.value = []
    currentTask.value = null
    total.value = 0
    page.value = 1
  }

  return {
    // 状态
    tasks,
    currentTask,
    loading,
    total,
    page,
    pageSize,

    // 计算属性
    runningTasks,
    stoppedTasks,

    // 方法
    fetchTasks,
    addTask,
    editTask,
    removeTask,
    runTask,
    stopTask,
    setCurrentTask,
    reset
  }
})
