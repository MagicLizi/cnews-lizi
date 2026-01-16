<template>
  <div class="page-container">
    <div class="page-header">
      <h2>仪表盘</h2>
      <el-button type="primary" @click="refreshData">
        <el-icon><Refresh /></el-icon>
        刷新数据
      </el-button>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stat-cards">
      <el-col :span="6">
        <div class="stat-card blue">
          <div class="stat-icon">
            <el-icon :size="32"><List /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.taskCount }}</div>
            <div class="stat-label">监控任务</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card green">
          <div class="stat-icon">
            <el-icon :size="32"><Document /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.contentCount }}</div>
            <div class="stat-label">采集内容</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card orange">
          <div class="stat-icon">
            <el-icon :size="32"><User /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.accountCount }}</div>
            <div class="stat-label">已登录账号</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card cyan">
          <div class="stat-icon">
            <el-icon :size="32"><TrendCharts /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.todayCount }}</div>
            <div class="stat-label">今日新增</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 平台数据分布 -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>平台数据分布</span>
          </template>
          <div class="platform-stats">
            <div
              v-for="platform in platformStats"
              :key="platform.name"
              class="platform-item"
            >
              <div class="platform-name">
                <span :class="['platform-icon', platform.key]">{{ platform.icon }}</span>
                {{ platform.name }}
              </div>
              <el-progress
                :percentage="platform.percentage"
                :color="platform.color"
                :stroke-width="10"
              />
              <span class="platform-count">{{ platform.count }}</span>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="12">
        <el-card>
          <template #header>
            <span>最近任务</span>
          </template>
          <el-table :data="recentTasks" style="width: 100%" size="small">
            <el-table-column prop="name" label="任务名称" />
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.status === 'running' ? 'success' : 'info'" size="small">
                  {{ row.status === 'running' ? '运行中' : '已停止' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="lastRunAt" label="最后运行" width="160" />
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Refresh, List, Document, User, TrendCharts } from '@element-plus/icons-vue'
import { getSystemStats, getRecentTasks } from '@/api/dashboard'
import type { SystemStats, Task } from '@/types/api'

// 统计数据
const stats = ref<SystemStats>({
  taskCount: 0,
  contentCount: 0,
  accountCount: 0,
  todayCount: 0
})

// 平台统计（只支持小红书、抖音、快手）
const platformStats = ref([
  { key: 'xiaohongshu', name: '小红书', icon: '红', count: 0, percentage: 0, color: '#fe2c55' },
  { key: 'douyin', name: '抖音', icon: '抖', count: 0, percentage: 0, color: '#000' },
  { key: 'kuaishou', name: '快手', icon: '快', count: 0, percentage: 0, color: '#ff4906' }
])

// 最近任务
const recentTasks = ref<Task[]>([])

// 获取统计数据
const fetchStats = async () => {
  try {
    const data = await getSystemStats()
    stats.value = data
  } catch (error) {
    console.error('获取统计数据失败:', error)
  }
}

// 获取最近任务
const fetchRecentTasks = async () => {
  try {
    const data = await getRecentTasks()
    recentTasks.value = data
  } catch (error) {
    console.error('获取最近任务失败:', error)
  }
}

// 刷新数据
const refreshData = () => {
  fetchStats()
  fetchRecentTasks()
}

onMounted(() => {
  refreshData()
})
</script>

<style lang="scss" scoped>
.stat-cards {
  .stat-card {
    display: flex;
    align-items: center;
    gap: 15px;

    .stat-icon {
      opacity: 0.8;
    }

    .stat-info {
      .stat-value {
        font-size: 28px;
        font-weight: bold;
      }

      .stat-label {
        font-size: 14px;
        opacity: 0.8;
      }
    }
  }
}

.platform-stats {
  .platform-item {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 15px;

    .platform-name {
      width: 80px;
      display: flex;
      align-items: center;
      gap: 5px;

      .platform-icon {
        width: 20px;
        height: 20px;
        border-radius: 4px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 12px;
        color: #fff;
        background-color: currentColor;
      }
    }

    .el-progress {
      flex: 1;
    }

    .platform-count {
      width: 50px;
      text-align: right;
      color: #909399;
    }
  }
}
</style>
