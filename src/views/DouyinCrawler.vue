<template>
  <div class="page-container">
    <div class="page-header">
      <h2>抖音采集</h2>
    </div>

    <el-row :gutter="20">
      <!-- 左侧：采集配置 -->
      <el-col :span="10">
        <el-card class="config-card">
          <template #header>
            <div class="card-header">
              <span>采集配置</span>
            </div>
          </template>

          <el-form :model="crawlForm" label-width="120px" :rules="formRules" ref="formRef">
            <el-form-item label="搜索关键词" prop="keyword">
              <el-input
                v-model="crawlForm.keyword"
                placeholder="多个关键词用逗号分隔，如：美食,旅游,穿搭"
                clearable
              />
            </el-form-item>

            <el-form-item label="采集数量" prop="max_count">
              <el-input-number
                v-model="crawlForm.max_count"
                :min="1"
                :max="100"
                :step="10"
              />
              <span class="form-tip">个视频</span>
            </el-form-item>

            <el-form-item label="排序方式">
              <el-select v-model="crawlForm.sort_type" style="width: 100%">
                <el-option label="综合排序" :value="0" />
                <el-option label="最多点赞" :value="1" />
                <el-option label="最新发布" :value="2" />
              </el-select>
            </el-form-item>

            <el-form-item label="发布时间">
              <el-select v-model="crawlForm.publish_time" style="width: 100%">
                <el-option label="不限" :value="0" />
                <el-option label="一天内" :value="1" />
                <el-option label="一周内" :value="7" />
                <el-option label="半年内" :value="180" />
              </el-select>
            </el-form-item>

            <el-divider content-position="left">评论配置</el-divider>

            <el-form-item label="采集评论">
              <el-switch v-model="crawlForm.crawl_comments" />
            </el-form-item>

            <el-form-item label="每视频评论数" v-if="crawlForm.crawl_comments">
              <el-input-number
                v-model="crawlForm.max_comments_per_video"
                :min="10"
                :max="200"
                :step="10"
              />
              <span class="form-tip">条</span>
            </el-form-item>

            <el-form-item label="采集二级评论" v-if="crawlForm.crawl_comments">
              <el-switch v-model="crawlForm.crawl_sub_comments" />
            </el-form-item>

            <el-divider content-position="left">高级配置</el-divider>

            <el-form-item label="请求间隔">
              <el-input-number
                v-model="crawlForm.crawl_interval"
                :min="0.5"
                :max="5"
                :step="0.5"
                :precision="1"
              />
              <span class="form-tip">秒</span>
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                @click="startCrawl"
                :loading="isStarting"
                :disabled="isCrawling"
              >
                开始采集
              </el-button>
              <el-button
                type="danger"
                @click="stopCrawl"
                :disabled="!isCrawling"
              >
                停止采集
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>

      <!-- 右侧：采集进度 -->
      <el-col :span="14">
        <el-card class="progress-card">
          <template #header>
            <div class="card-header">
              <span>采集进度</span>
              <el-tag v-if="progress" :type="getStatusType(progress.status)" size="small">
                {{ getStatusText(progress.status) }}
              </el-tag>
            </div>
          </template>

          <div v-if="progress" class="progress-content">
            <!-- 进度统计 -->
            <el-row :gutter="20" class="stats-row">
              <el-col :span="8">
                <el-statistic title="视频进度">
                  <template #default>
                    <span class="stat-value">{{ progress.crawled_videos }}</span>
                    <span class="stat-divider">/</span>
                    <span class="stat-total">{{ progress.total_videos }}</span>
                  </template>
                </el-statistic>
              </el-col>
              <el-col :span="8">
                <el-statistic title="已采集评论" :value="progress.total_comments" />
              </el-col>
              <el-col :span="8">
                <el-statistic title="任务ID">
                  <template #default>
                    <span class="task-id">{{ currentTaskId || '-' }}</span>
                  </template>
                </el-statistic>
              </el-col>
            </el-row>

            <!-- 进度条 -->
            <div class="progress-bar-section">
              <el-progress
                :percentage="progressPercentage"
                :status="progressStatus"
                :stroke-width="20"
                striped
                striped-flow
              />
            </div>

            <!-- 当前处理 -->
            <div class="current-video" v-if="progress.current_video">
              <el-icon><Loading /></el-icon>
              <span>正在处理视频: {{ progress.current_video }}</span>
            </div>

            <!-- 错误信息 -->
            <el-alert
              v-if="progress.error"
              :title="progress.error"
              type="error"
              show-icon
              :closable="false"
              style="margin-top: 16px;"
            />

            <!-- 时间信息 -->
            <div class="time-info">
              <p v-if="progress.started_at">开始时间: {{ formatTime(progress.started_at) }}</p>
              <p v-if="progress.finished_at">结束时间: {{ formatTime(progress.finished_at) }}</p>
            </div>
          </div>

          <el-empty v-else description="暂无采集任务" />
        </el-card>

        <!-- 历史任务 -->
        <el-card class="history-card" style="margin-top: 20px;">
          <template #header>
            <div class="card-header">
              <span>历史任务</span>
              <el-button text type="primary" @click="clearHistory" :disabled="taskHistory.length === 0">
                清空历史
              </el-button>
            </div>
          </template>

          <el-table :data="taskHistory" style="width: 100%" max-height="300">
            <el-table-column prop="task_id" label="任务ID" width="100" />
            <el-table-column prop="keyword" label="关键词" />
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)" size="small">
                  {{ getStatusText(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="结果" width="150">
              <template #default="{ row }">
                {{ row.crawled_videos }} 个 / {{ row.total_comments }} 评论
              </template>
            </el-table-column>
            <el-table-column prop="started_at" label="时间" width="180">
              <template #default="{ row }">
                {{ formatTime(row.started_at) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <!-- 登录二维码弹窗 -->
    <el-dialog
      v-model="loginDialogVisible"
      title="抖音扫码登录"
      width="400px"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      @close="handleLoginDialogClose"
    >
      <div class="login-dialog-content">
        <div class="qrcode-container">
          <div v-if="qrcodeLoading" class="qrcode-loading">
            <el-icon class="is-loading"><Loading /></el-icon>
            <p>正在获取二维码...</p>
          </div>
          <div v-else-if="qrcodeImageSrc" class="qrcode-wrapper">
            <img :src="qrcodeImageSrc" alt="登录二维码" class="qrcode-image" />
          </div>
          <div v-else class="qrcode-error">
            <el-icon><Warning /></el-icon>
            <p>获取二维码失败</p>
          </div>
        </div>

        <div class="login-status">
          <el-tag :type="getLoginStatusType(loginStatus)" size="large">
            {{ getLoginStatusText(loginStatus) }}
          </el-tag>
          <p v-if="loginUsername" class="username">用户: {{ loginUsername }}</p>
        </div>

        <div class="login-actions">
          <el-button @click="handleRefreshQrcode" :loading="qrcodeLoading" :disabled="loginStatus === 'scanned'">
            <el-icon><Refresh /></el-icon>
            刷新二维码
          </el-button>
          <el-button @click="handleCancelLogin">取消登录</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
defineOptions({ name: 'DouyinCrawler' })

import { ref, reactive, computed, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Loading, Refresh, Warning } from '@element-plus/icons-vue'
import type { FormInstance, FormRules } from 'element-plus'
import { douyinSearchCrawl, douyinGetProgress, douyinStopTask } from '@/api/crawler'
import type { DouyinCrawlProgress } from '@/api/crawler'
import { startLogin, checkLoginStatus as checkLoginStatusApi, refreshQrcode, cancelLogin, verifyLogin } from '@/api/account'
import type { LoginStatus } from '@/types/account'

// 表单引用
const formRef = ref<FormInstance>()

// 采集配置表单
const crawlForm = reactive({
  keyword: '',
  max_count: 20,
  sort_type: 0 as 0 | 1 | 2,
  publish_time: 0 as 0 | 1 | 7 | 180,
  crawl_comments: true,
  max_comments_per_video: 50,
  crawl_sub_comments: true,
  crawl_interval: 1.5
})

// 表单验证规则
const formRules: FormRules = {
  keyword: [
    { required: true, message: '请输入搜索关键词', trigger: 'blur' },
    { min: 1, max: 50, message: '关键词长度1-50个字符', trigger: 'blur' }
  ],
  max_count: [
    { required: true, message: '请输入采集数量', trigger: 'blur' }
  ]
}

// 状态
const isStarting = ref(false)
const currentTaskId = ref<string | null>(null)
const progress = ref<DouyinCrawlProgress | null>(null)
const taskHistory = ref<Array<DouyinCrawlProgress & { keyword: string }>>([])

// 轮询定时器
let pollTimer: ReturnType<typeof setInterval> | null = null

// 登录相关状态
const loginDialogVisible = ref(false)
const loginStatus = ref<LoginStatus>('waiting')
const loginUsername = ref('')
const loginSessionKey = ref('')
const loginExpireIn = ref(300)
const qrcodeBase64 = ref('')
const qrcodeLoading = ref(false)
let loginPollTimer: ReturnType<typeof setInterval> | null = null

// 二维码图片源
const qrcodeImageSrc = computed(() => {
  if (!qrcodeBase64.value) return ''
  if (qrcodeBase64.value.startsWith('data:image')) {
    return qrcodeBase64.value
  }
  return `data:image/png;base64,${qrcodeBase64.value}`
})

// 计算属性
const isCrawling = computed(() => {
  return progress.value?.status === 'running' || progress.value?.status === 'pending'
})

const progressPercentage = computed(() => {
  if (!progress.value || progress.value.total_videos === 0) return 0
  return Math.round((progress.value.crawled_videos / progress.value.total_videos) * 100)
})

const progressStatus = computed(() => {
  if (!progress.value) return ''
  switch (progress.value.status) {
    case 'completed': return 'success'
    case 'failed': return 'exception'
    default: return ''
  }
})

// 检查登录状态并启动登录流程
const checkLoginStatusAndLogin = async (): Promise<boolean> => {
  try {
    const res = await verifyLogin('douyin')
    if (res.is_valid) {
      return true
    }
    // 未登录，启动登录流程
    await startLoginProcess()
    return false
  } catch (error) {
    console.error('检查登录状态失败:', error)
    // 出错时也尝试启动登录流程
    await startLoginProcess()
    return false
  }
}

// 启动登录流程
const startLoginProcess = async () => {
  console.log('[抖音登录] 开始启动登录流程')

  // 先设置对话框可见
  loginDialogVisible.value = true
  qrcodeLoading.value = true
  loginStatus.value = 'waiting'
  loginUsername.value = ''
  qrcodeBase64.value = ''

  console.log('[抖音登录] 对话框已设置为可见:', loginDialogVisible.value)

  try {
    console.log('[抖音登录] 调用登录接口...')
    const res = await startLogin('douyin')
    console.log('[抖音登录] 登录接口返回:', res)

    loginSessionKey.value = res.session_key
    loginExpireIn.value = res.expire_in || 300

    if (res.qrcode_base64) {
      qrcodeBase64.value = res.qrcode_base64
      console.log('[抖音登录] 二维码获取成功，长度:', res.qrcode_base64.length)
    } else {
      console.warn('[抖音登录] 未获取到二维码数据')
      ElMessage.warning('未获取到二维码，请重试')
    }

    // 开始轮询登录状态
    startLoginPolling()
  } catch (error) {
    console.error('[抖音登录] 启动登录失败:', error)
    ElMessage.error('启动登录失败，请重试')
  } finally {
    qrcodeLoading.value = false
    console.log('[抖音登录] 加载状态已关闭')
  }
}

// 开始轮询登录状态
const startLoginPolling = () => {
  stopLoginPolling()
  loginPollTimer = setInterval(async () => {
    if (!loginSessionKey.value) {
      stopLoginPolling()
      return
    }
    try {
      const res = await checkLoginStatusApi('douyin', loginSessionKey.value)
      loginStatus.value = res.status
      if (res.username) {
        loginUsername.value = res.username
      }
      if (res.qrcode_base64) {
        qrcodeBase64.value = res.qrcode_base64
      }
      // 登录成功
      if (res.status === 'confirmed') {
        stopLoginPolling()
        loginDialogVisible.value = false
        ElMessage.success('登录成功')
        // 登录成功后自动开始采集
        doStartCrawl()
      }
      // 二维码过期
      if (res.status === 'expired') {
        stopLoginPolling()
        ElMessage.warning('二维码已过期，请刷新')
      }
    } catch (error) {
      console.error('检查登录状态失败:', error)
    }
  }, 2000)
}

// 停止登录轮询
const stopLoginPolling = () => {
  if (loginPollTimer) {
    clearInterval(loginPollTimer)
    loginPollTimer = null
  }
}

// 刷新二维码
const handleRefreshQrcode = async () => {
  if (!loginSessionKey.value) {
    await startLoginProcess()
    return
  }
  qrcodeLoading.value = true
  try {
    const res = await refreshQrcode('douyin', loginSessionKey.value)
    qrcodeBase64.value = res.qrcode_base64
    loginStatus.value = 'waiting'
    // 重新开始轮询
    startLoginPolling()
  } catch (error) {
    console.error('刷新二维码失败:', error)
    ElMessage.error('刷新二维码失败，请重试')
  } finally {
    qrcodeLoading.value = false
  }
}

// 取消登录
const handleCancelLogin = async () => {
  stopLoginPolling()
  if (loginSessionKey.value) {
    try {
      await cancelLogin('douyin', loginSessionKey.value)
    } catch (error) {
      console.error('取消登录失败:', error)
    }
  }
  loginDialogVisible.value = false
  loginSessionKey.value = ''
  qrcodeBase64.value = ''
}

// 登录对话框关闭处理
const handleLoginDialogClose = () => {
  stopLoginPolling()
  loginSessionKey.value = ''
  qrcodeBase64.value = ''
}

// 登录状态类型映射
const getLoginStatusType = (status: LoginStatus) => {
  const map: Record<LoginStatus, string> = {
    waiting: 'info',
    scanned: 'warning',
    confirmed: 'success',
    expired: 'danger',
    need_refresh: 'warning',
    need_verify: 'warning'
  }
  return map[status] || 'info'
}

// 登录状态文字映射
const getLoginStatusText = (status: LoginStatus) => {
  const map: Record<LoginStatus, string> = {
    waiting: '等待扫码',
    scanned: '已扫码，请在手机上确认',
    confirmed: '登录成功',
    expired: '二维码已过期',
    need_refresh: '需要刷新二维码',
    need_verify: '需要验证'
  }
  return map[status] || status
}

// 开始采集
const startCrawl = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
  } catch {
    return
  }

  // 先检查登录状态
  const isLoggedIn = await checkLoginStatusAndLogin()
  if (!isLoggedIn) {
    // 未登录，等待登录完成后会自动开始采集
    return
  }

  // 已登录，直接开始采集
  await doStartCrawl()
}

// 实际执行采集
const doStartCrawl = async () => {
  isStarting.value = true

  try {
    const res = await douyinSearchCrawl(crawlForm)
    currentTaskId.value = res.task_id

    ElMessage.success(`采集任务已启动，任务ID: ${res.task_id}`)

    // 初始化进度
    progress.value = {
      task_id: res.task_id,
      status: 'running',
      total_videos: 0,
      crawled_videos: 0,
      total_comments: 0,
      current_video: '',
      error: null,
      started_at: new Date().toISOString(),
      finished_at: null
    }

    // 开始轮询进度
    startPolling()

  } catch (error) {
    console.error('启动采集失败:', error)
    ElMessage.error('启动采集失败，请检查账号是否已登录')
  } finally {
    isStarting.value = false
  }
}

// 停止采集
const stopCrawl = async () => {
  if (!currentTaskId.value) return

  try {
    await ElMessageBox.confirm('确定要停止当前采集任务吗？', '确认停止', {
      type: 'warning'
    })

    await douyinStopTask(currentTaskId.value)
    ElMessage.success('任务已停止')

    // 停止轮询
    stopPolling()

    // 最后获取一次进度
    if (currentTaskId.value) {
      const finalProgress = await douyinGetProgress(currentTaskId.value)
      progress.value = finalProgress

      // 添加到历史
      addToHistory(finalProgress)
    }

  } catch (error) {
    if (error !== 'cancel') {
      console.error('停止任务失败:', error)
    }
  }
}

// 开始轮询进度
const startPolling = () => {
  stopPolling()

  pollTimer = setInterval(async () => {
    if (!currentTaskId.value) {
      stopPolling()
      return
    }

    try {
      const res = await douyinGetProgress(currentTaskId.value)
      progress.value = res

      // 如果任务完成或失败，停止轮询
      if (res.status === 'completed' || res.status === 'failed' || res.status === 'stopped') {
        stopPolling()
        addToHistory(res)

        if (res.status === 'completed') {
          ElMessage.success(`采集完成！共采集 ${res.crawled_videos} 个视频，${res.total_comments} 条评论`)
        } else if (res.status === 'failed') {
          ElMessage.error(`采集失败: ${res.error}`)
        }
      }

    } catch (error) {
      console.error('获取进度失败:', error)
    }
  }, 2000)
}

// 停止轮询
const stopPolling = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

// 添加到历史
const addToHistory = (prog: DouyinCrawlProgress) => {
  taskHistory.value.unshift({
    ...prog,
    keyword: crawlForm.keyword
  })

  // 只保留最近10条
  if (taskHistory.value.length > 10) {
    taskHistory.value = taskHistory.value.slice(0, 10)
  }
}

// 清空历史
const clearHistory = () => {
  taskHistory.value = []
}

// 状态类型映射
const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    pending: 'info',
    running: 'warning',
    completed: 'success',
    failed: 'danger',
    stopped: 'info'
  }
  return map[status] || 'info'
}

// 状态文字映射
const getStatusText = (status: string) => {
  const map: Record<string, string> = {
    pending: '等待中',
    running: '采集中',
    completed: '已完成',
    failed: '失败',
    stopped: '已停止'
  }
  return map[status] || status
}

// 格式化时间
const formatTime = (timeStr: string | null) => {
  if (!timeStr) return '-'
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN')
}

// 组件卸载时清理
onUnmounted(() => {
  stopPolling()
  stopLoginPolling()
})
</script>

<style lang="scss" scoped>
.config-card {
  .form-tip {
    margin-left: 8px;
    color: #909399;
    font-size: 14px;
  }

  :deep(.el-divider__text) {
    font-size: 13px;
    color: #606266;
  }
}

.progress-card {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .progress-content {
    .stats-row {
      margin-bottom: 24px;

      .stat-value {
        font-size: 24px;
        font-weight: 600;
        color: #409eff;
      }

      .stat-divider {
        margin: 0 4px;
        color: #909399;
      }

      .stat-total {
        font-size: 18px;
        color: #606266;
      }

      .task-id {
        font-family: monospace;
        font-size: 14px;
        color: #909399;
      }
    }

    .progress-bar-section {
      margin-bottom: 20px;
    }

    .current-video {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 12px 16px;
      background: #f5f7fa;
      border-radius: 4px;
      font-size: 14px;
      color: #606266;

      .el-icon {
        animation: rotating 2s linear infinite;
      }
    }

    .time-info {
      margin-top: 16px;
      font-size: 13px;
      color: #909399;

      p {
        margin: 4px 0;
      }
    }
  }
}

.history-card {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
}

@keyframes rotating {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

// 登录弹窗样式
.login-dialog-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 20px 0;

  .qrcode-container {
    width: 200px;
    height: 200px;
    display: flex;
    align-items: center;
    justify-content: center;
    border: 1px solid #ebeef5;
    border-radius: 8px;
    margin-bottom: 20px;

    .qrcode-loading,
    .qrcode-error {
      display: flex;
      flex-direction: column;
      align-items: center;
      color: #909399;

      .el-icon {
        font-size: 32px;
        margin-bottom: 8px;
      }
    }

    .qrcode-wrapper {
      .qrcode-image {
        width: 180px;
        height: 180px;
      }
    }
  }

  .login-status {
    text-align: center;
    margin-bottom: 20px;

    .username {
      margin-top: 8px;
      color: #409eff;
      font-weight: 500;
    }
  }

  .login-actions {
    display: flex;
    gap: 12px;
  }
}
</style>
