<template>
  <div class="page-container">
    <div class="page-header">
      <h2>账号管理</h2>
      <el-button @click="refreshAccounts">
        <el-icon><Refresh /></el-icon>
        刷新状态
      </el-button>
    </div>

    <el-alert
      title="账号登录说明"
      type="info"
      description="各平台需要登录后才能进行数据采集。点击扫码登录后，请使用手机 App 扫描弹出的二维码完成登录。"
      show-icon
      :closable="false"
      style="margin-bottom: 20px;"
    />

    <!-- 平台账号列表 -->
    <el-row :gutter="20">
      <el-col :span="8" v-for="account in accounts" :key="account.platform">
        <el-card class="account-card" :class="{ 'is-login': account.loginStatus === 'login' }">
          <div class="account-header">
            <div class="platform-info">
              <span :class="['platform-icon', account.platform]">
                {{ getPlatformIcon(account.platform) }}
              </span>
              <span class="platform-name">{{ getPlatformName(account.platform) }}</span>
            </div>
            <el-tag
              :type="getStatusTagType(account.loginStatus)"
              size="small"
            >
              {{ getStatusText(account.loginStatus) }}
            </el-tag>
          </div>

          <div class="account-body">
            <template v-if="account.loginStatus === 'login'">
              <div class="user-info">
                <el-icon><User /></el-icon>
                <span>{{ account.username || '已登录' }}</span>
              </div>
              <div class="login-time">
                登录时间: {{ account.loginTime || '-' }}
              </div>
            </template>
            <template v-else>
              <div class="login-tip">点击下方按钮进行登录</div>
            </template>
          </div>

          <div class="account-footer">
            <template v-if="account.loginStatus === 'login'">
              <el-button type="danger" plain size="small" @click="logout(account.platform)">
                退出登录
              </el-button>
            </template>
            <template v-else>
              <el-button
                type="primary"
                size="small"
                @click="handleStartLogin(account.platform)"
                :loading="loginLoading[account.platform]"
              >
                扫码登录
              </el-button>
            </template>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 登录等待对话框 -->
    <el-dialog
      v-model="loginDialogVisible"
      :title="`${getPlatformName(currentPlatform)} - 扫码登录`"
      width="420px"
      :close-on-click-modal="false"
      :show-close="true"
      @close="cancelLogin"
    >
      <div class="login-waiting-container">
        <!-- 加载中 -->
        <template v-if="qrcodeLoading">
          <div class="waiting-icon">
            <el-icon class="is-loading" :size="48" color="#409eff"><Loading /></el-icon>
          </div>
          <h3 class="waiting-title">正在获取二维码...</h3>
          <p class="waiting-desc">
            请稍候，正在加载 {{ getPlatformName(currentPlatform) }} 登录二维码
          </p>
        </template>

        <!-- 等待扫码 (显示二维码) -->
        <template v-else-if="currentLoginStatus === 'waiting' && qrcodeBase64">
          <div class="qrcode-container">
            <img
              :src="qrcodeImageSrc"
              alt="登录二维码"
              class="qrcode-image"
            />
          </div>
          <h3 class="waiting-title">请使用 {{ getPlatformName(currentPlatform) }} App 扫码</h3>
          <p class="waiting-desc">
            打开手机 App，扫描上方二维码完成登录
          </p>
          <div class="waiting-tips">
            <el-icon><InfoFilled /></el-icon>
            <span>扫码后请在手机上确认登录</span>
          </div>
        </template>

        <!-- 已扫码 -->
        <template v-else-if="currentLoginStatus === 'scanned'">
          <div class="waiting-icon scanned">
            <el-icon :size="48" color="#e6a23c"><Phone /></el-icon>
          </div>
          <h3 class="waiting-title">已扫码，请在手机上确认</h3>
          <p class="waiting-desc">
            请在手机上点击确认登录
          </p>
        </template>

        <!-- 登录成功 -->
        <template v-else-if="currentLoginStatus === 'confirmed'">
          <div class="waiting-icon success">
            <el-icon :size="48" color="#67c23a"><CircleCheck /></el-icon>
          </div>
          <h3 class="waiting-title success">登录成功！</h3>
          <p class="waiting-desc">
            {{ currentUsername ? `欢迎，${currentUsername}` : '账号已登录' }}
          </p>
        </template>

        <!-- 需要刷新二维码 -->
        <template v-else-if="currentLoginStatus === 'need_refresh'">
          <div class="qrcode-container" v-if="qrcodeBase64">
            <img
              :src="qrcodeImageSrc"
              alt="登录二维码"
              class="qrcode-image"
            />
          </div>
          <h3 class="waiting-title">二维码已刷新</h3>
          <p class="waiting-desc">
            请重新使用手机 App 扫描二维码
          </p>
        </template>

        <!-- 需要验证码 -->
        <template v-else-if="currentLoginStatus === 'need_verify'">
          <div class="waiting-icon warning">
            <el-icon :size="48" color="#e6a23c"><Warning /></el-icon>
          </div>
          <h3 class="waiting-title warning">需要验证</h3>
          <p class="waiting-desc">
            平台需要进行验证（如滑块验证），请稍后重试
          </p>
          <el-button type="primary" @click="handleStartLogin(currentPlatform)">
            重新登录
          </el-button>
        </template>

        <!-- 已过期或失败 -->
        <template v-else-if="currentLoginStatus === 'expired'">
          <div class="waiting-icon error">
            <el-icon :size="48" color="#f56c6c"><CircleClose /></el-icon>
          </div>
          <h3 class="waiting-title error">登录超时</h3>
          <p class="waiting-desc">
            会话已过期，请重新登录
          </p>
          <el-button type="primary" @click="handleStartLogin(currentPlatform)">
            重新登录
          </el-button>
        </template>

        <!-- 进度条 -->
        <div v-if="(currentLoginStatus === 'waiting' || currentLoginStatus === 'scanned' || currentLoginStatus === 'need_refresh') && !qrcodeLoading" class="progress-section">
          <el-progress
            :percentage="(loginExpireIn / 300) * 100"
            :show-text="false"
            :stroke-width="6"
            color="#409eff"
          />
          <p class="expire-text">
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
defineOptions({ name: 'AccountManagement' })

import { ref, reactive, computed, onMounted, onUnmounted, onActivated } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, User, Loading, InfoFilled, Phone, CircleCheck, CircleClose, Warning } from '@element-plus/icons-vue'
import { getAccounts, startLogin, checkLoginStatus, logoutAccount } from '@/api/account'
import type { Account, LoginStatus } from '@/types/account'

// 账号列表
const accounts = ref<Account[]>([])

// 登录状态
const loginLoading = reactive<Record<string, boolean>>({})

// 登录对话框
const loginDialogVisible = ref(false)
const currentPlatform = ref('')
const currentLoginStatus = ref<LoginStatus>('waiting')
const currentUsername = ref('')
const sessionKey = ref('')
const loginExpireIn = ref(300)

// 二维码相关
const qrcodeBase64 = ref('')
const qrcodeLoading = ref(false)

// 计算二维码图片 src
const qrcodeImageSrc = computed(() => {
  if (!qrcodeBase64.value) return ''
  // 如果已经包含 data:image 前缀，直接使用
  if (qrcodeBase64.value.startsWith('data:image')) {
    return qrcodeBase64.value
  }
  // 否则添加前缀
  return `data:image/png;base64,${qrcodeBase64.value}`
})

// 轮询定时器
let pollTimer: ReturnType<typeof setInterval> | null = null
let expireTimer: ReturnType<typeof setInterval> | null = null

// 平台映射（只支持小红书、抖音、快手）
const platformNameMap: Record<string, string> = {
  xiaohongshu: '小红书',
  douyin: '抖音',
  kuaishou: '快手'
}

const platformIconMap: Record<string, string> = {
  xiaohongshu: '红',
  douyin: '抖',
  kuaishou: '快'
}

const getPlatformName = (key: string) => platformNameMap[key] || key
const getPlatformIcon = (key: string) => platformIconMap[key] || key[0]

const getStatusTagType = (status: string) => {
  const map: Record<string, string> = {
    login: 'success',
    logout: 'info',
    expired: 'warning'
  }
  return map[status] || 'info'
}

const getStatusText = (status: string) => {
  const map: Record<string, string> = {
    login: '已登录',
    logout: '未登录',
    expired: '已过期'
  }
  return map[status] || '未知'
}

// 获取账号列表
const fetchAccounts = async () => {
  try {
    const res = await getAccounts()
    accounts.value = res.accounts
  } catch (error) {
    console.error('获取账号列表失败:', error)
  }
}

// 刷新账号状态
const refreshAccounts = () => {
  fetchAccounts()
  ElMessage.success('已刷新')
}

// 开始登录流程
const handleStartLogin = async (platform: string) => {
  currentPlatform.value = platform
  currentLoginStatus.value = 'waiting'
  currentUsername.value = ''
  loginExpireIn.value = 300
  qrcodeBase64.value = ''
  qrcodeLoading.value = true
  loginLoading[platform] = true

  // 显示对话框（先显示加载状态）
  loginDialogVisible.value = true

  try {
    // 启动登录 - 获取二维码
    const res = await startLogin(platform)
    sessionKey.value = res.session_key
    loginExpireIn.value = res.expire_in || 300

    // 设置二维码
    if (res.qrcode_base64) {
      qrcodeBase64.value = res.qrcode_base64
      console.log('[登录] 二维码获取成功')
    } else {
      console.warn('[登录] 未获取到二维码')
      ElMessage.warning('未获取到二维码，请重试')
    }

    qrcodeLoading.value = false

    // 开始轮询登录状态
    beginPolling(platform)
    // 开始倒计时
    startExpireCountdown()
  } catch (error) {
    console.error('启动登录失败:', error)
    ElMessage.error('启动登录失败，请重试')
    loginDialogVisible.value = false
    qrcodeLoading.value = false
  } finally {
    loginLoading[platform] = false
  }
}

// 开始轮询登录状态
const beginPolling = (platform: string) => {
  stopPolling()

  pollTimer = setInterval(async () => {
    try {
      const res = await checkLoginStatus(platform, sessionKey.value)
      console.log('[轮询] 状态:', res.status)

      currentLoginStatus.value = res.status

      if (res.status === 'scanned') {
        // 已扫码，等待确认
      } else if (res.status === 'confirmed') {
        // 登录成功
        currentUsername.value = res.username || ''
        stopPolling()
        ElMessage.success('登录成功')

        // 延迟关闭对话框
        setTimeout(() => {
          loginDialogVisible.value = false
          fetchAccounts()
        }, 1500)
      } else if (res.status === 'need_refresh') {
        // 二维码过期，使用返回的新二维码
        if (res.qrcode_base64) {
          qrcodeBase64.value = res.qrcode_base64
          console.log('[轮询] 二维码已刷新')
          // 重置为 waiting 状态以显示新二维码
          setTimeout(() => {
            currentLoginStatus.value = 'waiting'
          }, 1500)
        }
      } else if (res.status === 'need_verify') {
        // 需要验证码
        stopPolling()
      } else if (res.status === 'expired') {
        // 会话过期
        stopPolling()
        // 刷新账号列表（可能登录成功了）
        fetchAccounts()
      }
    } catch (error) {
      console.error('检查登录状态失败:', error)
    }
  }, 2000)
}

// 停止轮询
const stopPolling = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
  if (expireTimer) {
    clearInterval(expireTimer)
    expireTimer = null
  }
}

// 开始过期倒计时
const startExpireCountdown = () => {
  if (expireTimer) clearInterval(expireTimer)

  expireTimer = setInterval(() => {
    if (loginExpireIn.value > 0) {
      loginExpireIn.value--
    } else {
      currentLoginStatus.value = 'expired'
      stopPolling()
    }
  }, 1000)
}

// 取消登录
const cancelLogin = () => {
  stopPolling()
  loginDialogVisible.value = false
  sessionKey.value = ''
}

// 退出登录
const logout = async (platform: string) => {
  try {
    await ElMessageBox.confirm(
      `确定要退出${getPlatformName(platform)}登录吗？`,
      '确认退出',
      { type: 'warning' }
    )
    await logoutAccount(platform)
    ElMessage.success('已退出登录')
    fetchAccounts()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('退出登录失败:', error)
    }
  }
}

onMounted(() => {
  fetchAccounts()
})

// 页面被激活时（从 keep-alive 缓存中恢复）自动刷新账号状态
onActivated(() => {
  fetchAccounts()
})

onUnmounted(() => {
  stopPolling()
})
</script>

<style lang="scss" scoped>
.account-card {
  margin-bottom: 20px;
  transition: all 0.3s;

  &.is-login {
    border-color: #67c23a;
  }

  .account-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 15px;

    .platform-info {
      display: flex;
      align-items: center;
      gap: 10px;

      .platform-icon {
        width: 32px;
        height: 32px;
        border-radius: 6px;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #fff;
        font-weight: bold;

        &.xiaohongshu { background-color: #fe2c55; }
        &.douyin { background-color: #000; }
        &.kuaishou { background-color: #ff4906; }
      }

      .platform-name {
        font-size: 16px;
        font-weight: 500;
      }
    }
  }

  .account-body {
    min-height: 60px;

    .user-info {
      display: flex;
      align-items: center;
      gap: 5px;
      margin-bottom: 8px;
      color: #303133;
    }

    .login-time {
      font-size: 12px;
      color: #909399;
    }

    .login-tip {
      color: #909399;
      text-align: center;
      padding: 15px 0;
    }
  }

  .account-footer {
    text-align: center;
    padding-top: 15px;
    border-top: 1px solid #ebeef5;
  }
}

.login-waiting-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 30px 20px;
  text-align: center;

  .qrcode-container {
    margin-bottom: 20px;
    padding: 15px;
    background: #fff;
    border: 1px solid #ebeef5;
    border-radius: 8px;
    box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);

    .qrcode-image {
      width: 200px;
      height: 200px;
      display: block;
    }
  }

  .waiting-icon {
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

  .waiting-title {
    margin: 0 0 10px 0;
    font-size: 18px;
    font-weight: 500;
    color: #303133;

    &.success {
      color: #67c23a;
    }

    &.error {
      color: #f56c6c;
    }

    &.warning {
      color: #e6a23c;
    }
  }

  .waiting-desc {
    margin: 0 0 15px 0;
    font-size: 14px;
    color: #909399;
    line-height: 1.6;
  }

  .waiting-tips {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 10px 16px;
    background: #f4f4f5;
    border-radius: 4px;
    font-size: 13px;
    color: #606266;
  }

  .progress-section {
    width: 100%;
    max-width: 280px;
    margin-top: 25px;

    .expire-text {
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
