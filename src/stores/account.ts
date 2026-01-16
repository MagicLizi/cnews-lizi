/**
 * 账号状态管理
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getAccounts, getLoginQrcode, checkLoginStatus, logoutAccount } from '@/api/account'
import type { Account, LoginQrcodeResponse, LoginStatus } from '@/types/account'

export const useAccountStore = defineStore('account', () => {
  // 状态
  const accounts = ref<Account[]>([])
  const loading = ref(false)

  // 当前登录流程
  const currentPlatform = ref<string>('')
  const qrcodeUrl = ref<string>('')
  const qrcodeKey = ref<string>('')
  const loginStatus = ref<LoginStatus>('waiting')
  const pollingTimer = ref<NodeJS.Timeout | null>(null)

  // 计算属性
  const loggedInAccounts = computed(() =>
    accounts.value.filter(a => a.loginStatus === 'login')
  )

  const loggedInCount = computed(() => loggedInAccounts.value.length)

  // 获取账号状态
  function getAccountByPlatform(platform: string): Account | undefined {
    return accounts.value.find(a => a.platform === platform)
  }

  // 获取所有账号
  async function fetchAccounts() {
    loading.value = true
    try {
      const res = await getAccounts()
      accounts.value = res.accounts
    } finally {
      loading.value = false
    }
  }

  // 开始登录流程
  async function startLogin(platform: string): Promise<LoginQrcodeResponse> {
    currentPlatform.value = platform
    loginStatus.value = 'waiting'

    const res = await getLoginQrcode(platform)
    qrcodeUrl.value = res.qrcode_url
    qrcodeKey.value = res.qrcode_key

    // 开始轮询
    startPolling()

    return res
  }

  // 开始轮询登录状态
  function startPolling() {
    stopPolling()

    pollingTimer.value = setInterval(async () => {
      if (!currentPlatform.value || !qrcodeKey.value) {
        stopPolling()
        return
      }

      try {
        const res = await checkLoginStatus(currentPlatform.value, qrcodeKey.value)
        loginStatus.value = res.status as LoginStatus

        if (res.status === 'confirmed') {
          // 登录成功
          stopPolling()
          await fetchAccounts()
        } else if (res.status === 'expired') {
          // 二维码过期
          stopPolling()
        }
      } catch (error) {
        console.error('检查登录状态失败:', error)
      }
    }, 2000)
  }

  // 停止轮询
  function stopPolling() {
    if (pollingTimer.value) {
      clearInterval(pollingTimer.value)
      pollingTimer.value = null
    }
  }

  // 取消登录
  function cancelLogin() {
    stopPolling()
    currentPlatform.value = ''
    qrcodeUrl.value = ''
    qrcodeKey.value = ''
    loginStatus.value = 'waiting'
  }

  // 退出登录
  async function logout(platform: string) {
    await logoutAccount(platform)
    await fetchAccounts()
  }

  // 重置状态
  function reset() {
    stopPolling()
    accounts.value = []
    currentPlatform.value = ''
    qrcodeUrl.value = ''
    qrcodeKey.value = ''
    loginStatus.value = 'waiting'
  }

  return {
    // 状态
    accounts,
    loading,
    currentPlatform,
    qrcodeUrl,
    qrcodeKey,
    loginStatus,

    // 计算属性
    loggedInAccounts,
    loggedInCount,

    // 方法
    getAccountByPlatform,
    fetchAccounts,
    startLogin,
    stopPolling,
    cancelLogin,
    logout,
    reset
  }
})
