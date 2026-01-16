/**
 * Electron 主进程入口
 * 负责创建窗口和管理应用生命周期
 */
import { app, BrowserWindow, ipcMain } from 'electron'
import path from 'path'
import { PythonManager } from './python-manager'

// 禁用硬件加速（解决某些显卡兼容问题）
app.disableHardwareAcceleration()

// Python 进程管理器
let pythonManager: PythonManager | null = null

// 主窗口
let mainWindow: BrowserWindow | null = null

// 是否开发环境
const isDev = !app.isPackaged

/**
 * 创建主窗口
 */
function createWindow(): void {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1200,
    minHeight: 700,
    title: 'CNews 舆情监控系统',
    icon: path.join(__dirname, '../build/icons/icon.png'),
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js')
    },
    show: false // 先隐藏，加载完成后再显示
  })

  // 加载页面
  if (isDev) {
    // 开发环境加载本地开发服务器
    mainWindow.loadURL('http://localhost:5173')
    // 打开开发者工具
    mainWindow.webContents.openDevTools()
  } else {
    // 生产环境加载打包后的文件
    mainWindow.loadFile(path.join(__dirname, '../dist/index.html'))
  }

  // 页面加载完成后显示窗口
  mainWindow.once('ready-to-show', () => {
    mainWindow?.show()
  })

  // 窗口关闭事件
  mainWindow.on('closed', () => {
    mainWindow = null
  })
}

/**
 * 应用启动
 */
app.whenReady().then(async () => {
  console.log('正在启动 CNews...')

  // 启动 Python 后端
  pythonManager = new PythonManager()
  try {
    await pythonManager.start()
    console.log('Python 后端启动成功')
  } catch (error) {
    console.error('Python 后端启动失败:', error)
    // 可以选择继续启动前端，但显示错误提示
  }

  // 创建窗口
  createWindow()

  // macOS 特殊处理
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow()
    }
  })
})

/**
 * 所有窗口关闭时退出应用（Windows/Linux）
 */
app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit()
  }
})

/**
 * 应用退出前清理
 */
app.on('before-quit', async () => {
  console.log('正在关闭 CNews...')

  // 停止 Python 后端
  if (pythonManager) {
    pythonManager.stop()
  }
})

/**
 * IPC 通信处理
 */

// 获取应用信息
ipcMain.handle('get-app-info', () => {
  return {
    version: app.getVersion(),
    name: app.getName(),
    isDev
  }
})

// 获取 Python 后端状态
ipcMain.handle('get-backend-status', () => {
  return pythonManager?.isRunning() || false
})

// 重启 Python 后端
ipcMain.handle('restart-backend', async () => {
  if (pythonManager) {
    pythonManager.stop()
    await new Promise(resolve => setTimeout(resolve, 1000))
    await pythonManager.start()
    return true
  }
  return false
})
