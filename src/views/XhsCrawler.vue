<template>
  <div class="page-container">
    <div class="page-header">
      <h2>小红书采集</h2>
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
              <span class="form-tip">篇笔记</span>
            </el-form-item>

            <el-form-item label="排序方式">
              <el-select v-model="crawlForm.sort_type" style="width: 100%">
                <el-option label="综合排序" value="general" />
                <el-option label="最热优先" value="popularity_descending" />
                <el-option label="最新优先" value="time_descending" />
              </el-select>
            </el-form-item>

            <el-form-item label="笔记类型">
              <el-select v-model="crawlForm.note_type" style="width: 100%">
                <el-option label="全部" :value="0" />
                <el-option label="仅视频" :value="1" />
                <el-option label="仅图文" :value="2" />
              </el-select>
            </el-form-item>

            <el-divider content-position="left">评论配置</el-divider>

            <el-form-item label="采集评论">
              <el-switch v-model="crawlForm.crawl_comments" />
            </el-form-item>

            <el-form-item label="每篇评论数" v-if="crawlForm.crawl_comments">
              <el-input-number
                v-model="crawlForm.max_comments_per_note"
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
                <el-statistic title="笔记进度">
                  <template #default>
                    <span class="stat-value">{{ progress.crawled_notes }}</span>
                    <span class="stat-divider">/</span>
                    <span class="stat-total">{{ progress.total_notes }}</span>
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
            <div class="current-note" v-if="progress.current_note">
              <el-icon><Loading /></el-icon>
              <span>正在处理笔记: {{ progress.current_note }}</span>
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
                {{ row.crawled_notes }} 篇 / {{ row.total_comments }} 评论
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

    <!-- 登录二维码对话框 -->
    <el-dialog
      v-model="loginDialogVisible"
      title="小红书 - 扫码登录"
      width="420px"
      :close-on-click-modal="false"
      :show-close="true"
      @close="cancelLogin"
    >
      <div class="login-dialog-content">
        <!-- 加载中 -->
        <template v-if="qrcodeLoading">
          <div class="loading-icon">
            <el-icon class="is-loading" :size="48" color="#fe2c55"><Loading /></el-icon>
          </div>
          <h3>正在获取二维码...</h3>
          <p class="loading-desc">请稍候，正在加载小红书登录二维码</p>
        </template>

        <!-- 显示二维码 -->
        <template v-else-if="loginStatus === 'waiting' && qrcodeBase64">
          <div class="qrcode-box">
            <img :src="qrcodeImageSrc" alt="登录二维码" class="qrcode-img" />
          </div>
          <h3>请使用小红书 App 扫码</h3>
          <p class="scan-tip">打开小红书 App，扫描上方二维码完成登录</p>
        </template>

        <!-- 已扫码 -->
        <template v-else-if="loginStatus === 'scanned'">
          <div class="status-icon scanned">
            <el-icon :size="48" color="#e6a23c"><Iphone /></el-icon>
          </div>
          <h3>已扫码，请在手机上确认</h3>
        </template>

        <!-- 登录成功 -->
        <template v-else-if="loginStatus === 'confirmed'">
          <div class="status-icon success">
            <el-icon :size="48" color="#67c23a"><CircleCheck /></el-icon>
          </div>
          <h3 class="success-text">登录成功！</h3>
          <p>{{ loginUsername ? `欢迎，${loginUsername}` : '账号已登录' }}</p>
        </template>

        <!-- 过期 -->
        <template v-else-if="loginStatus === 'expired'">
          <div class="status-icon error">
            <el-icon :size="48" color="#f56c6c"><CircleClose /></el-icon>
          </div>
          <h3 class="error-text">登录超时</h3>
          <p>会话已过期，请重新登录</p>
          <el-button type="primary" @click="handleLogin">重新登录</el-button>
        </template>

        <!-- 需要验证 -->
        <template v-else-if="loginStatus === 'need_verify'">
          <div class="status-icon warning">
            <el-icon :size="48" color="#e6a23c"><Warning /></el-icon>
          </div>
          <h3 class="warning-text">需要验证</h3>
          <p>平台需要进行验证，请稍后重试</p>
          <el-button type="primary" @click="handleLogin">重新登录</el-button>
        </template>

        <!-- 倒计时 -->
        <div v-if="(loginStatus === 'waiting' || loginStatus === 'scanned') && !qrcodeLoading" class="countdown-bar">
          <el-progress
            :percentage="(loginExpireIn / 300) * 100"
            :show-text="false"
            :stroke-width="6"
            color="#fe2c55"
          />
          <p class="countdown-text">
            {{ Math.floor(loginExpireIn / 60) }}:{{ String(loginExpireIn % 60).padStart(2, '0') }} 后超时
          </p>
        </div>
      </div>

      <template #footer>
        <el-button @click="cancelLogin">取消</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
defineOptions({ name: 'XhsCrawler' })

import { ref, reactive, computed, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Loading, Iphone, CircleCheck, CircleClose, Warning } from '@element-plus/icons-vue'
import type { FormInstance, FormRules } from 'element-plus'
import { xhsSearchCrawl, xhsGetProgress, xhsStopTask } from '@/api/crawler'
import { verifyLogin, startLogin, checkLoginStatus } from '@/api/account'
import type { CrawlProgress } from '@/api/crawler'
import type { LoginStatus } from '@/types/account'

// 表单引用
const formRef = ref<FormInstance>()

// 采集配置表单
const crawlForm = reactive({
  keyword: '',
  max_count: 20,
  sort_type: 'general' as 'general' | 'popularity_descending' | 'time_descending',
  note_type: 0 as 0 | 1 | 2,
  crawl_comments: true,
  max_comments_per_note: 50,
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
const progress = ref<CrawlProgress | null>(null)
const taskHistory = ref<Array<CrawlProgress & { keyword: string }>>([])

// 登录相关状态
const loginDialogVisible = ref(false)
const loginStatus = ref<LoginStatus>('waiting')
const loginUsername = ref('')
const loginSessionKey = ref('')
const loginExpireIn = ref(300)
const qrcodeBase64 = ref('')
const qrcodeLoading = ref(false)

// 二维码图片 src
const qrcodeImageSrc = computed(() => {
  if (!qrcodeBase64.value) return ''
  if (qrcodeBase64.value.startsWith('data:image')) {
    return qrcodeBase64.value
  }
  return `data:image/png;base64,${qrcodeBase64.value}`
})

// 轮询定时器
let pollTimer: ReturnType<typeof setInterval> | null = null
let loginPollTimer: ReturnType<typeof setInterval> | null = null
let loginExpireTimer: ReturnType<typeof setInterval> | null = null

// 计算属性
const isCrawling = computed(() => {
  return progress.value?.status === 'running' || progress.value?.status === 'pending'
})

const progressPercentage = computed(() => {
  if (!progress.value || progress.value.total_notes === 0) return 0
  return Math.round((progress.value.crawled_notes / progress.value.total_notes) * 100)
})

const progressStatus = computed(() => {
  if (!progress.value) return ''
  switch (progress.value.status) {
    case 'completed': return 'success'
    case 'failed': return 'exception'
    default: return ''
  }
})

// 检查登录状态
const checkLoginStatusAndLogin = async (): Promise<boolean> => {
  try {
    const res = await verifyLogin('xiaohongshu')
    if (!res.is_valid) {
      ElMessage.warning(res.message + '，请先登录')
      // 直接显示登录对话框
      await handleLogin()
      // 等待登录完成
      return new Promise((resolve) => {
        const checkInterval = setInterval(() => {
          if (loginStatus.value === 'confirmed') {
            clearInterval(checkInterval)
            resolve(true)
          } else if (loginStatus.value === 'expired' || !loginDialogVisible.value) {
            clearInterval(checkInterval)
            resolve(false)
          }
        }, 500)
      })
    }
    return true
  } catch (error) {
    console.error('检查登录状态失败:', error)
    return false
  }
}

// 处理登录
const handleLogin = async () => {
  console.log('[小红书登录] 开始启动登录流程')

  loginStatus.value = 'waiting'
  loginUsername.value = ''
  loginExpireIn.value = 300
  qrcodeBase64.value = ''
  qrcodeLoading.value = true
  loginDialogVisible.value = true

  console.log('[小红书登录] 对话框已设置为可见:', loginDialogVisible.value)

  try {
    console.log('[小红书登录] 调用登录接口...')
    const res = await startLogin('xiaohongshu')
    console.log('[小红书登录] 登录接口返回:', res)

    loginSessionKey.value = res.session_key
    loginExpireIn.value = res.expire_in || 300

    if (res.qrcode_base64) {
      qrcodeBase64.value = res.qrcode_base64
      console.log('[小红书登录] 二维码获取成功，长度:', res.qrcode_base64.length)
    } else {
      console.warn('[小红书登录] 未获取到二维码数据')
      ElMessage.warning('未获取到二维码，请重试')
    }

    qrcodeLoading.value = false
    console.log('[小红书登录] 加载状态已关闭')

    // 开始轮询登录状态
    startLoginPolling()
    // 开始倒计时
    startLoginExpireCountdown()
  } catch (error) {
    console.error('[小红书登录] 启动登录失败:', error)
    ElMessage.error('启动登录失败，请重试')
    loginDialogVisible.value = false
    qrcodeLoading.value = false
  }
}

// 开始轮询登录状态
const startLoginPolling = () => {
  stopLoginPolling()

  loginPollTimer = setInterval(async () => {
    try {
      const res = await checkLoginStatus('xiaohongshu', loginSessionKey.value)
      console.log('[登录轮询] 状态:', res.status)

      loginStatus.value = res.status

      if (res.status === 'scanned') {
        // 已扫码
      } else if (res.status === 'confirmed') {
        // 登录成功
        loginUsername.value = res.username || ''
        stopLoginPolling()
        ElMessage.success('登录成功')

        setTimeout(() => {
          loginDialogVisible.value = false
        }, 1500)
      } else if (res.status === 'need_refresh') {
        // 刷新二维码
        if (res.qrcode_base64) {
          qrcodeBase64.value = res.qrcode_base64
          setTimeout(() => {
            loginStatus.value = 'waiting'
          }, 1500)
        }
      } else if (res.status === 'need_verify') {
        stopLoginPolling()
      } else if (res.status === 'expired') {
        stopLoginPolling()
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
  if (loginExpireTimer) {
    clearInterval(loginExpireTimer)
    loginExpireTimer = null
  }
}

// 开始登录过期倒计时
const startLoginExpireCountdown = () => {
  if (loginExpireTimer) clearInterval(loginExpireTimer)

  loginExpireTimer = setInterval(() => {
    if (loginExpireIn.value > 0) {
      loginExpireIn.value--
    } else {
      loginStatus.value = 'expired'
      stopLoginPolling()
    }
  }, 1000)
}

// 取消登录
const cancelLogin = () => {
  stopLoginPolling()
  loginDialogVisible.value = false
  loginSessionKey.value = ''
}

// 开始采集
const startCrawl = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
  } catch {
    return
  }

  // 检查登录状态
  const isLoggedIn = await checkLoginStatusAndLogin()
  if (!isLoggedIn) return

  isStarting.value = true

  try {
    const res = await xhsSearchCrawl(crawlForm)
    currentTaskId.value = res.task_id

    ElMessage.success(`采集任务已启动，任务ID: ${res.task_id}`)

    // 初始化进度
    progress.value = {
      task_id: res.task_id,
      status: 'running',
      total_notes: 0,
      crawled_notes: 0,
      total_comments: 0,
      current_note: '',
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

    await xhsStopTask(currentTaskId.value)
    ElMessage.success('任务已停止')

    // 停止轮询
    stopPolling()

    // 最后获取一次进度
    if (currentTaskId.value) {
      const finalProgress = await xhsGetProgress(currentTaskId.value)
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
      const res = await xhsGetProgress(currentTaskId.value)
      progress.value = res

      // 如果任务完成或失败，停止轮询
      if (res.status === 'completed' || res.status === 'failed' || res.status === 'stopped') {
        stopPolling()
        addToHistory(res)

        if (res.status === 'completed') {
          ElMessage.success(`采集完成！共采集 ${res.crawled_notes} 篇笔记，${res.total_comments} 条评论`)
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
const addToHistory = (prog: CrawlProgress) => {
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

    .current-note {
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

// 登录对话框样式
.login-dialog-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 20px;
  text-align: center;

  h3 {
    margin: 0 0 10px 0;
    font-size: 18px;
    font-weight: 500;
    color: #303133;

    &.success-text {
      color: #67c23a;
    }

    &.error-text {
      color: #f56c6c;
    }

    &.warning-text {
      color: #e6a23c;
    }
  }

  p {
    margin: 0;
    color: #909399;
    font-size: 14px;
  }

  .loading-icon {
    margin-bottom: 20px;
  }

  .qrcode-box {
    margin-bottom: 20px;
    padding: 15px;
    background: #fff;
    border: 1px solid #ebeef5;
    border-radius: 8px;
    box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);

    .qrcode-img {
      width: 200px;
      height: 200px;
      display: block;
    }
  }

  .scan-tip {
    margin-bottom: 15px;
  }

  .status-icon {
    margin-bottom: 20px;

    &.scanned {
      animation: pulse 1.5s ease-in-out infinite;
    }

    &.success {
      animation: bounce 0.5s ease;
    }

    &.error {
      animation: shake 0.5s ease;
    }

    &.warning {
      animation: pulse 1.5s ease-in-out infinite;
    }
  }

  .countdown-bar {
    width: 100%;
    max-width: 280px;
    margin-top: 25px;

    .countdown-text {
      margin-top: 8px;
      font-size: 12px;
      color: #909399;
    }
  }
}

@keyframes pulse {
  0%, 100% {
    transform: scale(1);
    opacity: 1;
  }
  50% {
    transform: scale(1.1);
    opacity: 0.8;
  }
}

@keyframes bounce {
  0%, 100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-10px);
  }
}

@keyframes shake {
  0%, 100% {
    transform: translateX(0);
  }
  25% {
    transform: translateX(-5px);
  }
  75% {
    transform: translateX(5px);
  }
}
</style>
