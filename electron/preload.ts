/**
 * Electron 预加载脚本
 * 在渲染进程中暴露安全的 API
 */
import { contextBridge, ipcRenderer } from 'electron'

// 暴露给渲染进程的 API
contextBridge.exposeInMainWorld('electronAPI', {
  // 获取应用信息
  getAppInfo: () => ipcRenderer.invoke('get-app-info'),

  // 获取后端状态
  getBackendStatus: () => ipcRenderer.invoke('get-backend-status'),

  // 重启后端
  restartBackend: () => ipcRenderer.invoke('restart-backend'),

  // 平台信息
  platform: process.platform,

  // 版本信息
  versions: {
    node: process.versions.node,
    chrome: process.versions.chrome,
    electron: process.versions.electron
  }
})

// TypeScript 类型声明
declare global {
  interface Window {
    electronAPI: {
      getAppInfo: () => Promise<{
        version: string
        name: string
        isDev: boolean
      }>
      getBackendStatus: () => Promise<boolean>
      restartBackend: () => Promise<boolean>
      platform: NodeJS.Platform
      versions: {
        node: string
        chrome: string
        electron: string
      }
    }
  }
}
