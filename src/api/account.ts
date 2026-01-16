/**
 * 账号管理 API
 */
import http from './http'
import type { Account, LoginStatusResponse, LoginStartResponse } from '@/types/account'

/**
 * 获取所有账号状态
 */
export const getAccounts = (): Promise<{ accounts: Account[] }> => {
  return http.get('/api/accounts')
}

/**
 * 启动登录 - 获取二维码
 */
export const startLogin = (platform: string): Promise<LoginStartResponse> => {
  return http.post(`/api/accounts/${platform}/login/start`)
}

/**
 * 检查登录状态
 */
export const checkLoginStatus = (platform: string, sessionKey: string): Promise<LoginStatusResponse> => {
  return http.get(`/api/accounts/${platform}/login/status`, {
    params: { session_key: sessionKey }
  })
}

/**
 * 刷新二维码
 */
export const refreshQrcode = (platform: string, sessionKey: string): Promise<{ qrcode_base64: string }> => {
  return http.post(`/api/accounts/${platform}/login/refresh`, null, {
    params: { session_key: sessionKey }
  })
}

/**
 * 取消登录
 */
export const cancelLogin = (platform: string, sessionKey: string): Promise<void> => {
  return http.post(`/api/accounts/${platform}/login/cancel`, null, {
    params: { session_key: sessionKey }
  })
}

/**
 * 退出登录
 */
export const logoutAccount = (platform: string): Promise<void> => {
  return http.post(`/api/accounts/${platform}/logout`)
}

/**
 * 验证登录状态
 */
export const verifyLogin = (platform: string): Promise<{
  is_valid: boolean
  message: string
  username?: string
}> => {
  return http.get(`/api/accounts/${platform}/verify`)
}
