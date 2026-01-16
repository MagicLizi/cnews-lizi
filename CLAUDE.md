## 项目名称

CNews 舆情监控系统 - 一个用于收集主流平台基于关键词和关键内容，并且进行舆情分析的桌面应用工具

## 项目描述

基于 Electron + Vue 3 + Python FastAPI 构建的本地舆情监控桌面应用，支持多平台内容爬取。

### 技术栈

- **桌面框架**: Electron
- **前端**: Vue 3 + TypeScript + Element Plus
- **后端**: Python FastAPI
- **数据库**: SQLite
- **爬虫引擎**: 基于 Playwright 的自定义爬虫

### 支持平台

- 小红书 (xiaohongshu)
- 抖音 (douyin)
- 快手 (kuaishou)

## 项目结构

```
cnews/
├── electron/          # Electron 主进程
├── src/               # Vue 3 前端源码
├── backend/           # Python FastAPI 后端
│   ├── crawler/       # 自定义爬虫引擎模块
│   ├── media_crawler/ # MediaCrawler 爬虫模块 (来自 BettaFish/MindSpider)
│   ├── models/        # ORM 数据模型
│   ├── routers/       # API 路由
│   ├── services/      # 业务逻辑
│   └── utils/         # 工具函数
├── data/              # 数据目录 (数据库、Cookie、日志)
├── Docs/              # 项目文档
│   ├── 技术文档/      # 技术相关文档
│   └── 产品文档/      # 产品相关文档
└── build/             # 打包配置
```

## 项目规范

- 每次完成重要功能后，自动更新 README.md 的相关部分
- 当项目结构发生变化时，更新 CLAUDE.md 中的项目描述
- 完成任务后，在 CLAUDE.md 的"更新日志"部分记录变更
- Docs 目录是文档目录，需要为每一个独立的模块（功能）创建对应的文档
- 文档区分技术文档和产品文档，在 Docs 下对应子目录
- 所有代码都需要有明确的注释
- 所有接口都需要在接口文档中记录
- 任何新接口的增加和老接口的修改都需要修改接口文档

## 更新日志

### 2026-01-15 - 登录模块重构 (MindSpider 方式)

**重大改进:**
- 重构 LoginService 使用 MindSpider 的无头浏览器方式获取二维码
- 适配服务器部署场景，二维码通过 API 返回 base64 图片
- 前端直接显示二维码图片，无需打开浏览器窗口

**新增功能:**
- 启动登录接口返回二维码 base64 图片
- 支持二维码刷新 API
- 支持取消登录 API
- 登录状态检查支持 need_refresh、need_verify 状态

**修改文件:**
- `backend/services/login_service.py` - 完全重写，使用 MindSpider 方式
- `backend/services/account_service.py` - 更新支持 qrcode_base64
- `backend/routers/account.py` - 添加刷新二维码、取消登录接口
- `backend/schemas/account.py` - 添加 LoginStartResponse，更新 LoginStatusResponse
- `src/views/AccountManagement.vue` - 更新显示二维码图片
- `src/api/account.ts` - 更新 API 类型定义
- `src/types/account.ts` - 添加 LoginStartResponse 类型

**接口变更:**
- `POST /api/accounts/{platform}/login/start` - 返回增加 qrcode_base64 字段
- `GET /api/accounts/{platform}/login/status` - 返回增加 qrcode_base64 字段
- `POST /api/accounts/{platform}/login/refresh` - 新增：刷新二维码
- `POST /api/accounts/{platform}/login/cancel` - 新增：取消登录

### 2026-01-15 - MindSpider 集成修复与文档更新

**修复:**
- 修复后端启动时 `ImportError: cannot import name 'db' from 'database'` 错误
- 将 `media_crawler/main.py` 重命名为 `crawler_main.py` 避免与 uvicorn 的 main:app 导入冲突
- 修改 `media_platform/*/` 的 `__init__.py` 文件，只导出 Client 类避免导入链冲突
- 将 MindSpider 配置项（ENABLE_GET_SUB_COMMENTS 等）添加到 `backend/config.py`

**文档更新:**
- 更新接口文档：添加抖音爬虫 API、快手爬虫 API
- 更新架构文档：添加 MindSpider 集成章节（架构概述、客户端管理器、爬取流程、配置项、签名机制）
- 更新后端模块结构说明

**修改文件:**
- `backend/config.py` - 添加 MindSpider 配置变量
- `backend/media_crawler/crawler_main.py` - 从 main.py 重命名
- `backend/media_crawler/media_platform/douyin/__init__.py` - 只导出 DouYinClient
- `backend/media_crawler/media_platform/xhs/__init__.py` - 只导出 XiaoHongShuClient
- `backend/media_crawler/media_platform/kuaishou/__init__.py` - 只导出 KuaiShouClient
- `Docs/技术文档/01-架构设计.md` - 添加 MindSpider 集成章节
- `Docs/技术文档/02-接口文档.md` - 添加抖音、快手爬虫 API 文档

### 2025-01-15 - 完整整合 MindSpider 爬虫模块

**重大改进:**
- 完整整合 BettaFish 项目的 MindSpider/MediaCrawler 爬虫模块
- 所有平台爬虫服务现在都使用 MindSpider 客户端
- 创建 MindSpiderClientManager 统一管理 Playwright 浏览器上下文和客户端
- 解决了 MindSpider 的依赖问题（config、var、proxy_ip_pool 等）
- 移除了微博和B站平台支持，专注于小红书、抖音、快手三个平台

**新增文件:**
- `backend/services/mindspider_client.py` - MindSpider 客户端包装器
- `backend/media_crawler/config.py` - 简化的 MindSpider 配置文件

**修改文件:**
- `backend/services/xhs_crawler_service.py` - 重写使用 MindSpider XiaoHongShuClient
- `backend/services/douyin_crawler_service.py` - 重写使用 MindSpider DouYinClient
- `backend/services/kuaishou_crawler_service.py` - 重写使用 MindSpider KuaiShouClient
- `backend/media_crawler/var.py` - 移除 aiomysql 依赖
- `backend/media_crawler/tools/crawler_util.py` - 修复 proxy_ip_pool 导入
- `backend/media_crawler/media_platform/douyin/help.py` - 修复 douyin.js 路径
- `backend/media_crawler/media_platform/kuaishou/graphql.py` - 修复 GraphQL 文件路径
- `backend/requirements.txt` - 添加 xhshow、PyExecJS 依赖

**技术细节:**
- 小红书：使用 xhshow 库进行签名，MindSpider XiaoHongShuClient
- 抖音：使用 execjs + douyin.js 进行签名，MindSpider DouYinClient
- 快手：使用 GraphQL API，MindSpider KuaiShouClient

### 2025-01-15 - 集成 MindSpider/MediaCrawler (初始)

**重大改进:**
- 集成 BettaFish 项目的 MindSpider/MediaCrawler 爬虫模块
- 创建 LoginService 适配层，统一管理各平台的二维码登录
- 使用 Playwright 浏览器方式获取二维码，更稳定可靠

**新增文件:**
- `backend/media_crawler/` - MediaCrawler 爬虫核心模块
- `backend/services/login_service.py` - 登录服务适配层

**修改文件:**
- `backend/services/account_service.py` - 改用 LoginService 获取二维码

**支持平台:**
- 小红书 (xiaohongshu)
- 抖音 (douyin)
- 快手 (kuaishou)

### 2025-01-15 - OpenRouter 设置持久化修复

**修复:**
- 修复 OpenRouter API 配置和模型选择不持久化的问题
- Settings.vue 页面加载时，如果已有 API Key，自动加载模型列表
- 添加设置相关接口的 DEBUG 日志

### 2024-01-15 (第二次更新) - 功能完善

**完善功能:**
- 完善后端 services 模块 (TaskService, CrawlerService, AccountService)
- 完善后端 utils 模块 (CookieManager, logger)
- 完善前端 Pinia 状态管理 (task, account, settings, content stores)
- 完善小红书爬虫 (使用 Playwright 浏览器方式)
- 完善抖音爬虫 (使用 Playwright 浏览器方式)
- 完善快手爬虫 (使用 Playwright 浏览器方式)
- 创建打包配置文件 (PyInstaller build.spec, electron-builder.json)
- 创建开发和打包脚本 (dev.bat/sh, build.bat/sh)

**文档:**
- 创建部署打包文档

**待完善:**
- 测试各平台爬虫功能
- 测试扫码登录功能
- 完整打包测试

### 2024-01-15 - 项目初始化

**新增功能:**
- 完成项目基础架构搭建
- 创建 Electron + Vue 3 前端框架
- 创建 Python FastAPI 后端框架
- 实现 SQLite 数据库模型 (tasks, contents, accounts, settings)
- 实现基础 API 接口 (任务管理、内容查询、账号管理、系统设置)
- 创建爬虫引擎基础框架
- 实现微博、B站爬虫示例
- 创建小红书、抖音、快手爬虫占位文件

**文档:**
- 创建架构设计文档
- 创建接口文档
- 创建数据库设计文档
- 创建产品需求文档