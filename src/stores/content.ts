/**
 * 内容数据状态管理
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getContents, getContent, deleteContent, exportContents } from '@/api/content'
import type { Content, ContentFilter, PaginatedResponse } from '@/types/content'
import type { Platform } from '@/types/api'

export const useContentStore = defineStore('content', () => {
  // 状态
  const contents = ref<Content[]>([])
  const currentContent = ref<Content | null>(null)
  const loading = ref(false)
  const total = ref(0)
  const page = ref(1)
  const pageSize = ref(20)

  // 筛选条件
  const filter = ref<Partial<ContentFilter>>({})

  // 计算属性
  const hasContents = computed(() => contents.value.length > 0)

  const totalPages = computed(() => Math.ceil(total.value / pageSize.value))

  // 获取内容列表
  async function fetchContents(params?: Partial<ContentFilter>) {
    loading.value = true
    try {
      const queryParams: ContentFilter = {
        page: params?.page || page.value,
        page_size: params?.page_size || pageSize.value,
        ...filter.value,
        ...params
      }

      const res = await getContents(queryParams)
      contents.value = res.items
      total.value = res.total
      page.value = res.page
      pageSize.value = res.page_size
    } finally {
      loading.value = false
    }
  }

  // 获取内容详情
  async function fetchContent(id: number) {
    loading.value = true
    try {
      currentContent.value = await getContent(id)
    } finally {
      loading.value = false
    }
  }

  // 删除内容
  async function removeContent(id: number) {
    await deleteContent(id)
    // 从列表中移除
    contents.value = contents.value.filter(c => c.id !== id)
    total.value -= 1
    // 如果是当前查看的内容，清除
    if (currentContent.value?.id === id) {
      currentContent.value = null
    }
  }

  // 导出内容
  async function exportData(params: {
    task_id?: number
    platform?: Platform
    format?: 'json' | 'csv'
  }) {
    await exportContents(params)
  }

  // 设置筛选条件
  function setFilter(newFilter: Partial<ContentFilter>) {
    filter.value = { ...filter.value, ...newFilter }
  }

  // 清除筛选条件
  function clearFilter() {
    filter.value = {}
  }

  // 设置当前内容
  function setCurrentContent(content: Content | null) {
    currentContent.value = content
  }

  // 重置状态
  function reset() {
    contents.value = []
    currentContent.value = null
    total.value = 0
    page.value = 1
    filter.value = {}
  }

  return {
    // 状态
    contents,
    currentContent,
    loading,
    total,
    page,
    pageSize,
    filter,

    // 计算属性
    hasContents,
    totalPages,

    // 方法
    fetchContents,
    fetchContent,
    removeContent,
    exportData,
    setFilter,
    clearFilter,
    setCurrentContent,
    reset
  }
})
