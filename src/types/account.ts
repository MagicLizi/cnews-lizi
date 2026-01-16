/**
 * 账号相关类型定义
 */
import type { Platform } from './api'

// 登录状态
export type LoginStatus = 'waiting' | 'scanned' | 'confirmed' | 'expired' | 'need_refresh' | 'need_verify'

// 账号状态
export type AccountStatus = 'login' | 'logout' | 'expired'

// 账号
export interface Account {
  platform: Platform
  username: string | null
  loginStatus: AccountStatus
  loginTime: string | null
  updatedAt: string
}

// 启动登录响应
export interface LoginStartResponse {
  session_key: string
  expire_in: number
  qrcode_base64?: string  // 二维码 base64 图片
}

// 登录二维码响应 (兼容旧接口)
export interface LoginQrcodeResponse {
  qrcode_url: string
  qrcode_key: string
  expire_in: number
}

// 登录状态响应
export interface LoginStatusResponse {
  status: LoginStatus
  username?: string
  cookies?: Record<string, string>
  qrcode_base64?: string  // 刷新后的二维码
}
