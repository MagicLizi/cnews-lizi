<template>
  <div class="page-container">
    <div class="page-header">
      <h2>数据采集</h2>
    </div>

    <el-row :gutter="20">
      <!-- 采集配置 -->
      <el-col :span="10">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>采集配置</span>
            </div>
          </template>

          <el-form :model="crawlForm" label-width="120px" :rules="formRules" ref="formRef">
            <el-form-item label="采集平台" prop="platforms">
              <el-checkbox-group v-model="crawlForm.platforms">
                <el-checkbox label="xiaohongshu">小红书</el-checkbox>
                <el-checkbox label="douyin">抖音</el-checkbox>
                <el-checkbox label="kuaishou">快手</el-checkbox>
              </el-checkbox-group>
            </el-form-item>

            <el-form-item label="搜索关键词" prop="keyword">
              <el-input
                v-model="crawlForm.keyword"
                placeholder="多个关键词用逗号分隔，如：美食,旅游,穿搭"
                clearable
              />
            </el-form-item>

            <el-form-item label="每平台采集数量" prop="max_count">
              <el-input-number
                v-model="crawlForm.max_count"
                :min="1"
                :max="100"
                :step="10"
              />
              <span class="form-tip">条内容</span>
            </el-form-item>

            <el-form-item label="采集评论">
              <el-switch v-model="crawlForm.crawl_comments" />
            </el-form-item>

            <el-form-item v-if="crawlForm.crawl_comments" label="每条最大评论数">
              <el-input-number
                v-model="crawlForm.max_comments"
                :min="10"
                :max="200"
                :step="10"
              />
            </el-form-item>

            <el-form-item label="采集间隔">
              <el-input-number
                v-model="crawlForm.crawl_interval"
                :min="0.5"
                :max="10"
                :step="0.5"
                :precision="1"
              />
              <span class="form-tip">秒</span>
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                @click="startCrawl"
                :loading="isAnyRunning"
                :disabled="isAnyRunning"
              >
                {{ isAnyRunning ? '采集中...' : '开始采集' }}
              </el-button>
              <el-button v-if="isAnyRunning" type="danger" @click="stopAllCrawl">
                停止全部
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>

      <!-- 采集进度 -->
      <el-col :span="14">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>采集进度</span>
              <el-button v-if="taskList.length > 0" type="primary" link size="small" @click="clearFinished">
                清除已完成
              </el-button>
            </div>
          </template>

          <div v-if="taskList.length === 0" class="empty-state">
            <el-empty description="暂无采集任务" />
          </div>

          <div v-else class="task-list">
            <div
              v-for="task in taskList"
              :key="task.task_id"
              class="task-item"
              :class="{ 'is-running': task.status === 'running' }"
            >
              <div class="task-header">
                <el-tag :type="getPlatformTagType(task.platform)" size="small">
                  {{ getPlatformName(task.platform) }}
                </el-tag>
                <span class="task-keyword">{{ task.keyword }}</span>
                <el-tag
                  :type="getStatusTagType(task.status)"
                  size="small"
                  class="task-status"
                >
                  {{ getStatusText(task.status) }}
                </el-tag>
              </div>

              <div class="task-progress">
                <el-progress
                  :percentage="getProgressPercent(task)"
                  :status="task.status === 'completed' ? 'success' : task.status === 'error' ? 'exception' : ''"
                />
                <div class="progress-text">
                  内容: {{ task.crawled || 0 }}/{{ task.total || 0 }}
                  <span v-if="task.comments !== undefined">
                    | 评论: {{ task.comments || 0 }}
                  </span>
                </div>
              </div>

              <div v-if="task.error" class="task-error">
                {{ task.error }}
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
defineOptions({ name: 'DataCrawler' })

import { ref, reactive, computed, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import {
  xhsSearchCrawl, xhsGetProgress, xhsStopTask,
  douyinSearchCrawl, douyinGetProgress, douyinStopTask,
  kuaishouSearchCrawl, kuaishouGetProgress, kuaishouStopTask
} from '@/api/crawler'
import { getAccounts } from '@/api/account'

// 路由
const router = useRouter()

// 表单引用
const formRef = ref<FormInstance>()

// 表单数据
const crawlForm = reactive({
  platforms: ['xiaohongshu'] as string[],
  keyword: '',
  max_count: 20,
  crawl_comments: true,
  max_comments: 50,
  crawl_interval: 1.5
})

// 表单验证规则
const formRules: FormRules = {
  platforms: [
    { type: 'array', required: true, message: '请选择至少一个平台', trigger: 'change' }
  ],
  keyword: [
    { required: true, message: '请输入搜索关键词', trigger: 'blur' }
  ]
}

// 任务列表
interface TaskItem {
  task_id: string
  platform: string
  keyword: string
  status: string
  total: number
  crawled: number
  comments: number
  error?: string
}
const taskList = ref<TaskItem[]>([])

// 轮询定时器
const pollTimers: Record<string, number> = {}

// 平台名称映射
const platformNameMap: Record<string, string> = {
  xiaohongshu: '小红书',
  douyin: '抖音',
  kuaishou: '快手'
}

const platformTagTypeMap: Record<string, string> = {
  xiaohongshu: 'danger',
  douyin: '',
  kuaishou: 'warning'
}

const getPlatformName = (key: string) => platformNameMap[key] || key
const getPlatformTagType = (key: string) => platformTagTypeMap[key] || ''

const getStatusTagType = (status: string) => {
  switch (status) {
    case 'running': return ''
    case 'completed': return 'success'
    case 'error': return 'danger'
    case 'stopped': return 'info'
    default: return 'info'
  }
}

const getStatusText = (status: string) => {
  switch (status) {
    case 'running': return '采集中'
    case 'completed': return '已完成'
    case 'error': return '出错'
    case 'stopped': return '已停止'
    default: return status
  }
}

const getProgressPercent = (task: TaskItem) => {
  if (!task.total) return 0
  return Math.round((task.crawled / task.total) * 100)
}

// 是否有正在运行的任务
const isAnyRunning = computed(() => {
  return taskList.value.some(t => t.status === 'running')
})

// 检查平台登录状态
const checkLoginStatus = async (platforms: string[]): Promise<string[]> => {
  try {
    const res = await getAccounts()
    const accounts = res.accounts || []

    // 找出未登录的平台
    const notLoggedIn: string[] = []
    for (const platform of platforms) {
      const account = accounts.find(a => a.platform === platform)
      // 注意：属性名是 loginStatus，值是 'login'
      if (!account || account.loginStatus !== 'login') {
        notLoggedIn.push(platform)
      }
    }
    return notLoggedIn
  } catch (error) {
    console.error('检查登录状态失败:', error)
    return platforms // 出错时假设都未登录
  }
}

// 开始采集
const startCrawl = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  const { platforms, keyword, max_count, crawl_comments, max_comments, crawl_interval } = crawlForm

  // 检查登录状态
  const notLoggedIn = await checkLoginStatus(platforms)
  if (notLoggedIn.length > 0) {
    const platformNames = notLoggedIn.map(p => getPlatformName(p)).join('、')
    try {
      await ElMessageBox.confirm(
        `以下平台未登录：${platformNames}\n\n请先登录后再进行采集。`,
        '登录提示',
        {
          confirmButtonText: '前往登录',
          cancelButtonText: '取消',
          type: 'warning'
        }
      )
      // 跳转到账号管理页面
      router.push('/accounts')
    } catch {
      // 用户取消
    }
    return
  }

  // 为每个平台启动采集任务
  for (const platform of platforms) {
    try {
      let response: any

      if (platform === 'xiaohongshu') {
        response = await xhsSearchCrawl({
          keyword,
          max_count,
          crawl_comments,
          max_comments_per_note: max_comments,
          crawl_interval
        })
      } else if (platform === 'douyin') {
        response = await douyinSearchCrawl({
          keyword,
          max_count,
          crawl_comments,
          max_comments_per_video: max_comments,
          crawl_interval
        })
      } else if (platform === 'kuaishou') {
        response = await kuaishouSearchCrawl({
          keyword,
          max_count,
          crawl_comments,
          max_comments_per_video: max_comments,
          crawl_interval
        })
      }

      if (response?.task_id) {
        // 添加到任务列表
        const keywords = response.keywords || [keyword]
        taskList.value.unshift({
          task_id: response.task_id,
          platform,
          keyword: keywords.join(', '),
          status: 'running',
          total: 0,
          crawled: 0,
          comments: 0
        })

        // 开始轮询进度
        startPolling(response.task_id, platform)
      }
    } catch (error: any) {
      ElMessage.error(`${getPlatformName(platform)}采集启动失败: ${error.message || '未知错误'}`)
    }
  }
}

// 轮询进度
const startPolling = (taskId: string, platform: string) => {
  const poll = async () => {
    try {
      let progress: any

      if (platform === 'xiaohongshu') {
        progress = await xhsGetProgress(taskId)
      } else if (platform === 'douyin') {
        progress = await douyinGetProgress(taskId)
      } else if (platform === 'kuaishou') {
        progress = await kuaishouGetProgress(taskId)
      }

      if (progress) {
        // 更新任务列表
        const task = taskList.value.find(t => t.task_id === taskId)
        if (task) {
          task.status = progress.status
          task.total = progress.total_notes || progress.total_videos || 0
          task.crawled = progress.crawled_notes || progress.crawled_videos || 0
          task.comments = progress.total_comments || 0
          task.error = progress.error
        }

        // 如果完成或出错，停止轮询
        if (progress.status === 'completed' || progress.status === 'error' || progress.status === 'stopped') {
          clearInterval(pollTimers[taskId])
          delete pollTimers[taskId]
        }
      }
    } catch (error) {
      console.error('获取进度失败:', error)
    }
  }

  // 立即执行一次
  poll()
  // 每2秒轮询一次
  pollTimers[taskId] = window.setInterval(poll, 2000)
}

// 停止所有采集
const stopAllCrawl = async () => {
  try {
    await ElMessageBox.confirm('确定要停止所有采集任务吗？', '提示', {
      type: 'warning'
    })

    for (const task of taskList.value) {
      if (task.status === 'running') {
        try {
          if (task.platform === 'xiaohongshu') {
            await xhsStopTask(task.task_id)
          } else if (task.platform === 'douyin') {
            await douyinStopTask(task.task_id)
          } else if (task.platform === 'kuaishou') {
            await kuaishouStopTask(task.task_id)
          }
        } catch (e) {
          console.error('停止任务失败:', e)
        }
      }
    }

    ElMessage.success('已发送停止指令')
  } catch {
    // 用户取消
  }
}

// 清除已完成的任务
const clearFinished = () => {
  taskList.value = taskList.value.filter(t => t.status === 'running')
}

// 组件卸载时清理定时器
onUnmounted(() => {
  Object.values(pollTimers).forEach(timer => clearInterval(timer))
})
</script>

<style lang="scss" scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.form-tip {
  margin-left: 8px;
  color: #909399;
  font-size: 13px;
}

.empty-state {
  padding: 40px 0;
}

.task-list {
  .task-item {
    padding: 16px;
    border: 1px solid #ebeef5;
    border-radius: 8px;
    margin-bottom: 12px;

    &:last-child {
      margin-bottom: 0;
    }

    &.is-running {
      border-color: #409eff;
      background: #f0f9ff;
    }

    .task-header {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 12px;

      .task-keyword {
        flex: 1;
        font-weight: 500;
        color: #303133;
      }
    }

    .task-progress {
      .progress-text {
        margin-top: 4px;
        font-size: 12px;
        color: #909399;
      }
    }

    .task-error {
      margin-top: 8px;
      padding: 8px;
      background: #fef0f0;
      border-radius: 4px;
      color: #f56c6c;
      font-size: 12px;
    }
  }
}
</style>
