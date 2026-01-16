# CNews 舆情监控系统

一个用于收集主流平台基于关键词和关键内容，并且进行舆情分析的桌面应用工具。

## 功能特性

- **多平台支持**: 微博、小红书、抖音、快手、B站
- **关键词监控**: 基于关键词实时爬取各平台内容
- **一键启动**: 桌面应用，无需额外配置即可使用
- **数据展示**: 直观的数据列表和筛选功能
- **账号管理**: 扫码登录各平台账号
- **AI 分析**: 集成 OpenRouter，支持多种 AI 模型进行舆情分析

## 技术栈

| 组件 | 技术 |
|-----|------|
| 桌面框架 | Electron |
| 前端 | Vue 3 + TypeScript + Element Plus |
| 后端 | Python FastAPI |
| 数据库 | SQLite |
| 爬虫引擎 | 基于 Playwright 的自定义爬虫 |

## 系统要求

- Windows 10+ / macOS 10.15+ / Linux
- Node.js 18+
- Python 3.9+
- 内存: 4GB+
- 磁盘空间: 500MB+

## 快速开始

### 方式一：使用开发脚本

**Windows:**
```batch
scripts\dev.bat
```

**macOS/Linux:**
```bash
chmod +x scripts/dev.sh
./scripts/dev.sh
```

### 方式二：手动启动

1. **安装依赖**

```bash
# 安装前端依赖
npm install

# 安装 Python 依赖
cd backend
pip install -r requirements.txt
playwright install chromium
```

2. **启动开发服务**

```bash
# 终端 1: 启动后端
cd backend
python main.py
# API 文档: http://localhost:8000/docs

# 终端 2: 启动前端
npm run dev
# 前端地址: http://localhost:5173

# 或者同时启动前端和 Electron
npm run dev:electron
```

## 打包构建

### 打包 Python 后端

```bash
cd backend
pip install pyinstaller
pyinstaller build.spec --clean --noconfirm
```

### 打包 Electron 应用

```bash
# Windows
npm run build:win

# macOS
npm run build:mac

# Linux
npm run build:linux

# 所有平台
npm run build:all
```

### 使用打包脚本

**Windows:**
```batch
scripts\build.bat
```

**macOS/Linux:**
```bash
chmod +x scripts/build.sh
./scripts/build.sh
```

## 项目结构

```
cnews/
├── electron/          # Electron 主进程
│   ├── main.ts        # 主进程入口
│   ├── preload.ts     # 预加载脚本
│   └── python-manager.ts  # Python 进程管理
├── src/               # Vue 3 前端源码
│   ├── views/         # 页面组件
│   ├── components/    # 通用组件
│   ├── stores/        # Pinia 状态管理
│   ├── api/           # API 接口
│   └── types/         # TypeScript 类型定义
├── backend/           # Python 后端
│   ├── crawler/       # 爬虫模块
│   │   ├── base_spider.py      # 爬虫基类
│   │   ├── weibo_spider.py     # 微博爬虫
│   │   ├── bilibili_spider.py  # B站爬虫
│   │   ├── xiaohongshu_spider.py  # 小红书爬虫
│   │   ├── douyin_spider.py    # 抖音爬虫
│   │   └── kuaishou_spider.py  # 快手爬虫
│   ├── models/        # ORM 数据模型
│   ├── routers/       # API 路由
│   ├── services/      # 业务逻辑
│   └── utils/         # 工具函数
├── data/              # 数据目录
│   ├── cnews.db       # SQLite 数据库
│   ├── cookies/       # 平台 Cookie
│   └── logs/          # 运行日志
├── scripts/           # 开发和打包脚本
├── Docs/              # 项目文档
└── build/             # 打包资源
```

## API 文档

启动后端后访问: http://localhost:8000/docs

主要接口：

| 接口 | 说明 |
|-----|------|
| GET /api/tasks | 任务列表 |
| POST /api/tasks | 创建任务 |
| POST /api/tasks/{id}/run | 执行任务 |
| GET /api/contents | 内容列表 |
| GET /api/accounts | 账号状态 |
| POST /api/accounts/{platform}/login/qrcode | 获取登录二维码 |
| GET /api/settings | 系统设置 |

## 文档

- [架构设计](./Docs/技术文档/01-架构设计.md)
- [接口文档](./Docs/技术文档/02-接口文档.md)
- [数据库设计](./Docs/技术文档/03-数据库设计.md)
- [部署打包](./Docs/技术文档/06-部署打包.md)
- [产品需求](./Docs/产品文档/01-产品需求.md)

## 常见问题

### 1. 后端启动失败

确保已安装 Python 依赖：
```bash
cd backend
pip install -r requirements.txt
```

### 2. 爬虫无法获取数据

部分平台需要登录后才能搜索，请先在账号管理页面扫码登录。

### 3. Playwright 浏览器缺失

首次使用需要安装浏览器：
```bash
playwright install chromium
```

## 许可证

MIT License
