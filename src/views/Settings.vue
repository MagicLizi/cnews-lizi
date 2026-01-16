<template>
  <div class="page-container">
    <div class="page-header">
      <h2>系统设置</h2>
    </div>

    <el-tabs v-model="activeTab">
      <!-- OpenRouter 配置 -->
      <el-tab-pane label="AI 服务配置" name="openrouter">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>OpenRouter API 配置</span>
              <el-link type="primary" href="https://openrouter.ai" target="_blank">
                获取 API Key
              </el-link>
            </div>
          </template>

          <el-form :model="openrouterForm" label-width="120px">
            <el-form-item label="API Key">
              <el-input
                v-model="openrouterForm.apiKey"
                type="password"
                show-password
                placeholder="请输入 OpenRouter API Key"
                style="width: 400px;"
              />
              <el-button
                type="primary"
                plain
                style="margin-left: 10px;"
                @click="testApiKey"
                :loading="testingApiKey"
              >
                测试连接
              </el-button>
            </el-form-item>

            <el-form-item label="默认模型">
              <el-select
                v-model="openrouterForm.defaultModel"
                placeholder="请选择默认模型"
                style="width: 400px;"
                :loading="loadingModels"
                filterable
              >
                <el-option
                  v-for="model in models"
                  :key="model.id"
                  :label="model.name"
                  :value="model.id"
                >
                  <div class="model-option">
                    <span class="model-name">{{ model.name }}</span>
                    <span class="model-price">
                      ${{ model.pricing.prompt }}/1K tokens
                    </span>
                  </div>
                </el-option>
              </el-select>
              <el-button
                style="margin-left: 10px;"
                @click="refreshModels"
                :loading="loadingModels"
              >
                刷新列表
              </el-button>
            </el-form-item>

            <el-form-item>
              <el-button type="primary" @click="saveOpenrouterConfig" :loading="saving">
                保存配置
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-tab-pane>

      <!-- 爬虫配置 -->
      <el-tab-pane label="爬虫配置" name="crawler">
        <el-card>
          <template #header>
            <span>爬虫参数配置</span>
          </template>

          <el-form :model="crawlerForm" label-width="160px">
            <el-form-item label="默认爬取数量">
              <el-input-number
                v-model="crawlerForm.maxContentPerTask"
                :min="10"
                :max="500"
                :step="10"
              />
              <span class="form-tip">每次任务执行时，每个平台最多爬取的内容数量</span>
            </el-form-item>

            <el-form-item label="请求间隔 (秒)">
              <el-input-number
                v-model="crawlerForm.crawlerInterval"
                :min="1"
                :max="30"
                :step="1"
              />
              <span class="form-tip">每次请求之间的等待时间，避免被平台限流</span>
            </el-form-item>

            <el-form-item>
              <el-button type="primary" @click="saveCrawlerConfig" :loading="saving">
                保存配置
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-tab-pane>

      <!-- 系统信息 -->
      <el-tab-pane label="系统信息" name="system">
        <el-card>
          <template #header>
            <span>系统信息</span>
          </template>

          <el-descriptions :column="2" border>
            <el-descriptions-item label="应用版本">{{ systemInfo.version }}</el-descriptions-item>
            <el-descriptions-item label="Python 版本">{{ systemInfo.pythonVersion }}</el-descriptions-item>
            <el-descriptions-item label="数据库大小">{{ formatSize(systemInfo.databaseSize) }}</el-descriptions-item>
            <el-descriptions-item label="内容总数">{{ systemInfo.contentCount }}</el-descriptions-item>
            <el-descriptions-item label="任务总数">{{ systemInfo.taskCount }}</el-descriptions-item>
          </el-descriptions>

          <div style="margin-top: 20px;">
            <el-button type="danger" @click="clearCrawlerData">
              清除历史爬虫数据
            </el-button>
            <span class="form-tip">清除所有采集的内容和评论数据，任务和账号配置将保留</span>
          </div>
        </el-card>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getSettings,
  updateSettings,
  getOpenRouterModels,
  testOpenRouterKey,
  getSystemInfo,
  clearAllData
} from '@/api/settings'
import type { OpenRouterModel, SystemInfo } from '@/types/settings'

// 当前 Tab
const activeTab = ref('openrouter')

// OpenRouter 配置
const openrouterForm = reactive({
  apiKey: '',
  defaultModel: ''
})
const models = ref<OpenRouterModel[]>([])
const loadingModels = ref(false)
const testingApiKey = ref(false)

// 爬虫配置
const crawlerForm = reactive({
  maxContentPerTask: 100,
  crawlerInterval: 2
})

// 系统信息
const systemInfo = ref<SystemInfo>({
  version: '1.0.0',
  pythonVersion: '',
  databaseSize: 0,
  contentCount: 0,
  taskCount: 0
})

// 保存状态
const saving = ref(false)

// 获取设置
const fetchSettings = async () => {
  try {
    const res = await getSettings()
    openrouterForm.apiKey = res.openrouter_api_key || ''
    openrouterForm.defaultModel = res.default_model || ''
    crawlerForm.maxContentPerTask = res.max_content_per_task || 100
    crawlerForm.crawlerInterval = res.crawler_interval || 2

    // 如果已配置 API Key，自动加载模型列表
    if (openrouterForm.apiKey) {
      await refreshModels()
    }
  } catch (error) {
    console.error('获取设置失败:', error)
  }
}

// 测试 API Key
const testApiKey = async () => {
  if (!openrouterForm.apiKey) {
    ElMessage.warning('请先输入 API Key')
    return
  }

  testingApiKey.value = true
  try {
    const res = await testOpenRouterKey(openrouterForm.apiKey)
    if (res.valid) {
      ElMessage.success('API Key 有效')
      refreshModels()
    } else {
      ElMessage.error(res.error || 'API Key 无效')
    }
  } catch (error) {
    console.error('测试失败:', error)
    ElMessage.error('测试失败')
  } finally {
    testingApiKey.value = false
  }
}

// 刷新模型列表
const refreshModels = async () => {
  if (!openrouterForm.apiKey) {
    ElMessage.warning('请先配置 API Key')
    return
  }

  loadingModels.value = true
  try {
    const res = await getOpenRouterModels(openrouterForm.apiKey)
    models.value = res.models
  } catch (error) {
    console.error('获取模型列表失败:', error)
    ElMessage.error('获取模型列表失败')
  } finally {
    loadingModels.value = false
  }
}

// 保存 OpenRouter 配置
const saveOpenrouterConfig = async () => {
  saving.value = true
  try {
    await updateSettings({
      openrouter_api_key: openrouterForm.apiKey,
      default_model: openrouterForm.defaultModel
    })
    ElMessage.success('保存成功')
  } catch (error) {
    console.error('保存失败:', error)
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

// 保存爬虫配置
const saveCrawlerConfig = async () => {
  saving.value = true
  try {
    await updateSettings({
      max_content_per_task: crawlerForm.maxContentPerTask,
      crawler_interval: crawlerForm.crawlerInterval
    })
    ElMessage.success('保存成功')
  } catch (error) {
    console.error('保存失败:', error)
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

// 获取系统信息
const fetchSystemInfo = async () => {
  try {
    const res = await getSystemInfo()
    systemInfo.value = res
  } catch (error) {
    console.error('获取系统信息失败:', error)
  }
}

// 格式化文件大小
const formatSize = (bytes: number) => {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

// 清除爬虫数据（二次确认）
const clearCrawlerData = async () => {
  try {
    // 第一次确认
    await ElMessageBox.confirm(
      '此操作将清除所有采集的内容和评论数据，此操作不可恢复！',
      '警告',
      { type: 'warning', confirmButtonText: '继续', cancelButtonText: '取消' }
    )

    // 第二次确认：要求输入确认文字
    const { value } = await ElMessageBox.prompt(
      '请输入 "确认删除" 以继续操作',
      '二次确认',
      {
        confirmButtonText: '确认清除',
        cancelButtonText: '取消',
        inputPattern: /^确认删除$/,
        inputErrorMessage: '请输入正确的确认文字',
        type: 'warning'
      }
    )

    if (value === '确认删除') {
      await clearAllData()
      ElMessage.success('历史爬虫数据已清除')
      fetchSystemInfo()
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('清除数据失败:', error)
    }
  }
}

onMounted(() => {
  fetchSettings()
  fetchSystemInfo()
})
</script>

<style lang="scss" scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.form-tip {
  margin-left: 10px;
  color: #909399;
  font-size: 12px;
}

.model-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;

  .model-name {
    flex: 1;
  }

  .model-price {
    color: #909399;
    font-size: 12px;
  }
}
</style>
