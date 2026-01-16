/**
 * Python 后端进程管理器
 * 负责启动、监控和停止 Python FastAPI 后端服务
 */
import { spawn, ChildProcess } from 'child_process'
import { app } from 'electron'
import path from 'path'
import http from 'http'

export class PythonManager {
  private pythonProcess: ChildProcess | null = null
  private isStarted: boolean = false
  private readonly port: number = 8000
  private readonly host: string = '127.0.0.1'

  /**
   * 启动 Python 后端服务
   */
  async start(): Promise<void> {
    const isDev = !app.isPackaged

    let command: string
    let args: string[]
    let cwd: string

    if (isDev) {
      // 开发环境：直接使用 python 命令
      command = 'python'
      args = ['main.py']
      cwd = path.join(__dirname, '../../backend')
    } else {
      // 生产环境：使用打包的可执行文件
      const resourcesPath = process.resourcesPath
      const executableName = process.platform === 'win32' ? 'cnews-backend.exe' : 'cnews-backend'
      command = path.join(resourcesPath, 'backend', executableName)
      args = []
      cwd = path.join(resourcesPath, 'backend')
    }

    console.log(`启动 Python 后端: ${command} ${args.join(' ')}`)
    console.log(`工作目录: ${cwd}`)

    // 启动进程
    this.pythonProcess = spawn(command, args, {
      cwd,
      env: {
        ...process.env,
        PYTHONIOENCODING: 'utf-8'
      },
      stdio: ['ignore', 'pipe', 'pipe']
    })

    // 监听标准输出
    this.pythonProcess.stdout?.on('data', (data: Buffer) => {
      const message = data.toString().trim()
      if (message) {
        console.log(`[Python] ${message}`)
      }
    })

    // 监听错误输出
    this.pythonProcess.stderr?.on('data', (data: Buffer) => {
      const message = data.toString().trim()
      if (message) {
        console.error(`[Python Error] ${message}`)
      }
    })

    // 监听进程退出
    this.pythonProcess.on('exit', (code, signal) => {
      console.log(`Python 进程退出: code=${code}, signal=${signal}`)
      this.isStarted = false
      this.pythonProcess = null
    })

    // 监听进程错误
    this.pythonProcess.on('error', (error) => {
      console.error('Python 进程错误:', error)
      this.isStarted = false
    })

    // 等待服务启动
    await this.waitForServer()
    this.isStarted = true
  }

  /**
   * 等待服务器启动
   */
  private async waitForServer(): Promise<void> {
    const maxRetries = 30
    const retryInterval = 1000

    for (let i = 0; i < maxRetries; i++) {
      try {
        const isReady = await this.checkHealth()
        if (isReady) {
          console.log('Python 后端服务已就绪')
          return
        }
      } catch {
        // 忽略错误，继续重试
      }

      console.log(`等待 Python 后端启动... (${i + 1}/${maxRetries})`)
      await this.sleep(retryInterval)
    }

    throw new Error('Python 后端启动超时')
  }

  /**
   * 检查服务健康状态
   */
  private checkHealth(): Promise<boolean> {
    return new Promise((resolve) => {
      const req = http.request(
        {
          hostname: this.host,
          port: this.port,
          path: '/health',
          method: 'GET',
          timeout: 2000
        },
        (res) => {
          resolve(res.statusCode === 200)
        }
      )

      req.on('error', () => {
        resolve(false)
      })

      req.on('timeout', () => {
        req.destroy()
        resolve(false)
      })

      req.end()
    })
  }

  /**
   * 停止 Python 后端服务
   */
  stop(): void {
    if (this.pythonProcess) {
      console.log('正在停止 Python 后端...')

      // Windows 使用 taskkill，其他平台使用 SIGTERM
      if (process.platform === 'win32') {
        spawn('taskkill', ['/pid', String(this.pythonProcess.pid), '/f', '/t'])
      } else {
        this.pythonProcess.kill('SIGTERM')
      }

      this.pythonProcess = null
      this.isStarted = false
    }
  }

  /**
   * 检查服务是否正在运行
   */
  isRunning(): boolean {
    return this.isStarted && this.pythonProcess !== null
  }

  /**
   * 获取服务 URL
   */
  getUrl(): string {
    return `http://${this.host}:${this.port}`
  }

  /**
   * 休眠
   */
  private sleep(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms))
  }
}
