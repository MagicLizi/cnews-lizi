<template>
  <div class="page-container">
    <div class="page-header">
      <h2>数据中心</h2>
      <el-button @click="exportData">
        <el-icon><Download /></el-icon>
        导出数据
      </el-button>
    </div>

    <!-- 筛选区域 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm">
        <el-form-item label="关联任务">
          <el-select
            v-model="filterForm.taskId"
            placeholder="全部任务"
            clearable
            style="width: 180px;"
          >
            <el-option
              v-for="task in taskOptions"
              :key="task.id"
              :label="task.name"
              :value="task.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="平台">
          <el-select
            v-model="filterForm.platform"
            placeholder="全部平台"
            clearable
            style="width: 140px;"
          >
            <el-option label="小红书" value="xiaohongshu" />
            <el-option label="抖音" value="douyin" />
            <el-option label="快手" value="kuaishou" />
          </el-select>
        </el-form-item>

        <el-form-item label="时间范围">
          <el-date-picker
            v-model="filterForm.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 260px;"
          />
        </el-form-item>

        <el-form-item label="关键词">
          <el-input
            v-model="filterForm.keyword"
            placeholder="搜索关键词"
            clearable
            style="width: 160px;"
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="fetchContents">查询</el-button>
          <el-button @click="resetFilter">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 数据列表 -->
    <el-table
      :data="contents"
      v-loading="loading"
      style="width: 100%; margin-top: 20px;"
    >
      <el-table-column prop="platform" label="平台" min-width="80">
        <template #default="{ row }">
          <el-tag :type="getPlatformTagType(row.platform)" size="small">
            {{ getPlatformName(row.platform) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
      <el-table-column prop="authorName" label="作者" min-width="100" show-overflow-tooltip />
      <el-table-column label="互动数据" min-width="200">
        <template #default="{ row }">
          <!-- 点赞数 - 所有平台都有 -->
          <span class="stat-item" title="点赞数">
            <span class="icon-heart">♥</span>
            <span>{{ row.likeCount ?? 0 }}</span>
          </span>
          <!-- 收藏数 - 仅小红书 -->
          <span v-if="row.platform === 'xiaohongshu'" class="stat-item" title="收藏数">
            <el-icon><Star /></el-icon>
            <span>{{ row.collectCount ?? 0 }}</span>
          </span>
          <!-- 评论数 - 所有平台都有 -->
          <span class="stat-item" title="评论数">
            <el-icon><ChatDotRound /></el-icon>
            <span>{{ row.commentCount ?? 0 }}</span>
          </span>
          <!-- 播放数 - 仅抖音、快手 -->
          <span v-if="['douyin', 'kuaishou'].includes(row.platform)" class="stat-item" title="播放数">
            <el-icon><View /></el-icon>
            <span>{{ row.viewCount ?? 0 }}</span>
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="publishTime" label="发布时间" min-width="130">
        <template #default="{ row }">
          {{ formatDateTime(row.publishTime) }}
        </template>
      </el-table-column>
      <el-table-column prop="crawledAt" label="采集时间" min-width="130">
        <template #default="{ row }">
          {{ formatDateTime(row.crawledAt) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" min-width="150" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link size="small" @click="openUrl(row.url)">
            查看原文
          </el-button>
          <el-button type="success" link size="small" @click="showComments(row)">
            查看评论
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <el-pagination
      v-model:current-page="pagination.page"
      v-model:page-size="pagination.pageSize"
      :total="pagination.total"
      :page-sizes="[10, 20, 50, 100]"
      layout="total, sizes, prev, pager, next"
      style="margin-top: 20px; justify-content: flex-end;"
      @change="fetchContents"
    />

    <!-- 评论弹窗 -->
    <el-dialog
      v-model="commentDialogVisible"
      :title="`评论列表 - ${currentContent?.title || '无标题'}`"
      width="800px"
      destroy-on-close
    >
      <div class="comment-dialog-content">
        <!-- 内容摘要 -->
        <div class="content-summary" v-if="currentContent">
          <el-tag :type="getPlatformTagType(currentContent.platform)" size="small">
            {{ getPlatformName(currentContent.platform) }}
          </el-tag>
          <span class="author">{{ currentContent.authorName }}</span>
          <span class="stats">
            <span class="icon-heart">♥</span> {{ currentContent.likeCount || 0 }}
            <template v-if="currentContent.platform === 'xiaohongshu'">
              <el-icon style="margin-left: 12px;"><Star /></el-icon> {{ currentContent.collectCount || 0 }}
            </template>
            <el-icon style="margin-left: 12px;"><ChatDotRound /></el-icon> {{ currentContent.commentCount || 0 }}
            <template v-if="['douyin', 'kuaishou'].includes(currentContent.platform)">
              <el-icon style="margin-left: 12px;"><View /></el-icon> {{ currentContent.viewCount || 0 }}
            </template>
          </span>
        </div>

        <!-- 评论列表 -->
        <div class="comment-list" v-loading="commentLoading">
          <template v-if="comments.length > 0">
            <div
              v-for="comment in comments"
              :key="comment.id"
              class="comment-item"
              :class="{ 'is-reply': comment.parentCommentId }"
            >
              <div class="comment-header">
                <img
                  v-if="comment.avatar"
                  :src="comment.avatar"
                  class="avatar"
                  @error="handleAvatarError"
                />
                <div v-else class="avatar-placeholder">
                  {{ (comment.nickname || '匿名')[0] }}
                </div>
                <div class="user-info">
                  <span class="nickname">{{ comment.nickname || '匿名用户' }}</span>
                  <span class="meta">
                    <span v-if="comment.ipLocation" class="ip-location">{{ comment.ipLocation }}</span>
                    <span class="time">{{ formatDateTime(comment.createTime) }}</span>
                  </span>
                </div>
                <div class="comment-stats">
                  <span class="like-count">
                    <el-icon><Star /></el-icon> {{ comment.likeCount || 0 }}
                  </span>
                </div>
              </div>
              <div class="comment-text">{{ comment.commentText || '(无内容)' }}</div>
              <!-- 评论图片 -->
              <div class="comment-pictures" v-if="comment.pictures && comment.pictures.length > 0">
                <el-image
                  v-for="(pic, index) in comment.pictures"
                  :key="index"
                  :src="pic"
                  :preview-src-list="comment.pictures"
                  fit="cover"
                  class="comment-pic"
                />
              </div>
            </div>
          </template>
          <el-empty v-else description="暂无评论数据" />
        </div>

        <!-- 评论分页 -->
        <el-pagination
          v-if="commentPagination.total > 0"
          v-model:current-page="commentPagination.page"
          v-model:page-size="commentPagination.pageSize"
          :total="commentPagination.total"
          :page-sizes="[20, 50, 100]"
          layout="total, prev, pager, next"
          style="margin-top: 16px; justify-content: center;"
          @change="fetchComments"
        />
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Download, Star, ChatDotRound, View } from '@element-plus/icons-vue'
import { getContents, exportContents } from '@/api/content'
import { getComments } from '@/api/comment'
import { getTasks } from '@/api/task'
import type { Content } from '@/types/content'
import type { Comment } from '@/types/comment'
import type { Task } from '@/types/task'

// 数据列表
const contents = ref<Content[]>([])
const loading = ref(false)

// 任务选项
const taskOptions = ref<Task[]>([])

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0
})

// 筛选表单
const filterForm = reactive({
  taskId: null as number | null,
  platform: '',
  dateRange: [] as string[],
  keyword: ''
})

// 评论弹窗
const commentDialogVisible = ref(false)
const currentContent = ref<Content | null>(null)
const comments = ref<Comment[]>([])
const commentLoading = ref(false)
const commentPagination = reactive({
  page: 1,
  pageSize: 50,
  total: 0
})

// 平台名称映射（只支持小红书、抖音、快手）
const platformNameMap: Record<string, string> = {
  xiaohongshu: '小红书',
  douyin: '抖音',
  kuaishou: '快手'
}

const platformTagTypeMap: Record<string, string> = {
  xiaohongshu: 'danger',
  douyin: '',
  kuaishou: 'warning'
}

const getPlatformName = (key: string) => platformNameMap[key] || key
const getPlatformTagType = (key: string) => platformTagTypeMap[key] || ''

/**
 * 格式化时间为 年-月-日 小时:分钟
 */
const formatDateTime = (dateStr: string | null) => {
  if (!dateStr) return '-'
  try {
    const date = new Date(dateStr)
    if (isNaN(date.getTime())) return dateStr
    const year = date.getFullYear()
    const month = String(date.getMonth() + 1).padStart(2, '0')
    const day = String(date.getDate()).padStart(2, '0')
    const hours = String(date.getHours()).padStart(2, '0')
    const minutes = String(date.getMinutes()).padStart(2, '0')
    return `${year}-${month}-${day} ${hours}:${minutes}`
  } catch {
    return dateStr
  }
}

// 获取内容列表
const fetchContents = async () => {
  loading.value = true
  try {
    const params: Record<string, any> = {
      page: pagination.page,
      page_size: pagination.pageSize
    }

    if (filterForm.taskId) params.task_id = filterForm.taskId
    if (filterForm.platform) params.platform = filterForm.platform
    if (filterForm.keyword) params.keyword = filterForm.keyword
    if (filterForm.dateRange?.length === 2) {
      params.start_date = filterForm.dateRange[0]
      params.end_date = filterForm.dateRange[1]
    }

    const res = await getContents(params)
    contents.value = res.items
    pagination.total = res.total
  } catch (error) {
    console.error('获取内容列表失败:', error)
  } finally {
    loading.value = false
  }
}

// 获取任务选项
const fetchTaskOptions = async () => {
  try {
    const res = await getTasks({ page: 1, page_size: 100 })
    taskOptions.value = res.items
  } catch (error) {
    console.error('获取任务列表失败:', error)
  }
}

// 重置筛选
const resetFilter = () => {
  filterForm.taskId = null
  filterForm.platform = ''
  filterForm.dateRange = []
  filterForm.keyword = ''
  pagination.page = 1
  fetchContents()
}

// 打开原文链接
const openUrl = (url: string) => {
  if (url) {
    window.open(url, '_blank')
  } else {
    ElMessage.warning('暂无链接')
  }
}

// 显示评论弹窗
const showComments = async (content: Content) => {
  currentContent.value = content
  commentPagination.page = 1
  commentDialogVisible.value = true
  await fetchComments()
}

// 获取评论列表
const fetchComments = async () => {
  if (!currentContent.value) return

  commentLoading.value = true
  try {
    const res = await getComments({
      content_id: currentContent.value.id,
      page: commentPagination.page,
      page_size: commentPagination.pageSize
    })
    comments.value = res.items
    commentPagination.total = res.total
  } catch (error) {
    console.error('获取评论列表失败:', error)
    ElMessage.error('获取评论失败')
  } finally {
    commentLoading.value = false
  }
}

// 头像加载失败处理
const handleAvatarError = (e: Event) => {
  const img = e.target as HTMLImageElement
  img.style.display = 'none'
}

// 导出数据
const exportData = async () => {
  try {
    const params: Record<string, any> = { format: 'csv' }
    if (filterForm.taskId) params.task_id = filterForm.taskId
    if (filterForm.platform) params.platform = filterForm.platform

    await exportContents(params)
    ElMessage.success('导出成功')
  } catch (error) {
    console.error('导出失败:', error)
    ElMessage.error('导出失败')
  }
}

onMounted(() => {
  fetchContents()
  fetchTaskOptions()
})
</script>

<style lang="scss" scoped>
.filter-card {
  margin-bottom: 0;
}

.stat-item {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  margin-right: 10px;
  color: #909399;
  font-size: 13px;
}

// 评论弹窗样式
.comment-dialog-content {
  .content-summary {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 16px;
    background: #f5f7fa;
    border-radius: 8px;
    margin-bottom: 16px;

    .author {
      font-weight: 500;
      color: #303133;
    }

    .stats {
      margin-left: auto;
      display: flex;
      align-items: center;
      gap: 4px;
      color: #909399;
      font-size: 13px;
    }
  }

  .comment-list {
    max-height: 500px;
    overflow-y: auto;

    .comment-item {
      padding: 16px;
      border-bottom: 1px solid #ebeef5;

      &:last-child {
        border-bottom: none;
      }

      &.is-reply {
        margin-left: 40px;
        background: #fafafa;
        border-radius: 8px;
        border-bottom: none;
        margin-bottom: 8px;
      }

      .comment-header {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 8px;

        .avatar {
          width: 36px;
          height: 36px;
          border-radius: 50%;
          object-fit: cover;
        }

        .avatar-placeholder {
          width: 36px;
          height: 36px;
          border-radius: 50%;
          background: #409eff;
          color: #fff;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 14px;
          font-weight: 500;
        }

        .user-info {
          flex: 1;

          .nickname {
            font-weight: 500;
            color: #303133;
            font-size: 14px;
          }

          .meta {
            display: block;
            margin-top: 2px;
            font-size: 12px;
            color: #909399;

            .ip-location {
              margin-right: 8px;
            }
          }
        }

        .comment-stats {
          .like-count {
            display: flex;
            align-items: center;
            gap: 4px;
            color: #909399;
            font-size: 13px;
          }
        }
      }

      .comment-text {
        color: #606266;
        line-height: 1.6;
        font-size: 14px;
        word-break: break-all;
      }

      .comment-pictures {
        display: flex;
        gap: 8px;
        margin-top: 8px;
        flex-wrap: wrap;

        .comment-pic {
          width: 80px;
          height: 80px;
          border-radius: 4px;
          cursor: pointer;
        }
      }
    }
  }
}
</style>
