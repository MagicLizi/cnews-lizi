<template>
  <div class="page-container">
    <div class="page-header">
      <h2>任务管理</h2>
      <el-button type="primary" @click="showCreateDialog">
        <el-icon><Plus /></el-icon>
        新建任务
      </el-button>
    </div>

    <!-- 任务列表 -->
    <el-table :data="tasks" v-loading="loading" style="width: 100%">
      <el-table-column prop="name" label="任务名称" min-width="150" />
      <el-table-column label="关键词" min-width="200">
        <template #default="{ row }">
          <el-tag
            v-for="keyword in row.keywords.slice(0, 3)"
            :key="keyword"
            size="small"
            style="margin-right: 5px;"
          >
            {{ keyword }}
          </el-tag>
          <el-tag v-if="row.keywords.length > 3" size="small" type="info">
            +{{ row.keywords.length - 3 }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="监控平台" min-width="200">
        <template #default="{ row }">
          <el-tag
            v-for="platform in row.platforms"
            :key="platform"
            size="small"
            :type="getPlatformTagType(platform)"
            style="margin-right: 5px;"
          >
            {{ getPlatformName(platform) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 'running' ? 'success' : 'info'">
            {{ row.status === 'running' ? '运行中' : '已停止' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="lastRunAt" label="最后运行" width="180" />
      <el-table-column label="操作" width="280" fixed="right">
        <template #default="{ row }">
          <el-button
            v-if="row.status !== 'running'"
            type="primary"
            size="small"
            @click="runTask(row)"
          >
            执行
          </el-button>
          <el-button
            v-else
            type="warning"
            size="small"
            @click="stopTask(row)"
          >
            停止
          </el-button>
          <el-button size="small" @click="editTask(row)">编辑</el-button>
          <el-button type="danger" size="small" @click="deleteTask(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <el-pagination
      v-model:current-page="pagination.page"
      v-model:page-size="pagination.pageSize"
      :total="pagination.total"
      :page-sizes="[10, 20, 50]"
      layout="total, sizes, prev, pager, next"
      style="margin-top: 20px; justify-content: flex-end;"
      @change="fetchTasks"
    />

    <!-- 创建/编辑任务对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑任务' : '新建任务'"
      width="600px"
    >
      <el-form
        ref="formRef"
        :model="taskForm"
        :rules="formRules"
        label-width="100px"
      >
        <el-form-item label="任务名称" prop="name">
          <el-input v-model="taskForm.name" placeholder="请输入任务名称" />
        </el-form-item>

        <el-form-item label="关键词" prop="keywords">
          <el-select
            v-model="taskForm.keywords"
            multiple
            filterable
            allow-create
            default-first-option
            placeholder="输入关键词后按回车添加"
            style="width: 100%;"
          >
            <el-option
              v-for="item in taskForm.keywords"
              :key="item"
              :label="item"
              :value="item"
            />
          </el-select>
          <div class="form-tip">可输入多个关键词，按回车添加</div>
        </el-form-item>

        <el-form-item label="监控平台" prop="platforms">
          <el-checkbox-group v-model="taskForm.platforms">
            <el-checkbox label="xiaohongshu">小红书</el-checkbox>
            <el-checkbox label="douyin">抖音</el-checkbox>
            <el-checkbox label="kuaishou">快手</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">
          {{ isEdit ? '保存' : '创建' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import type { FormInstance, FormRules } from 'element-plus'
import { getTasks, createTask, updateTask, deleteTaskApi, runTaskApi, stopTaskApi } from '@/api/task'
import type { Task, TaskForm } from '@/types/task'

// 任务列表
const tasks = ref<Task[]>([])
const loading = ref(false)

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

// 对话框
const dialogVisible = ref(false)
const isEdit = ref(false)
const submitting = ref(false)
const formRef = ref<FormInstance>()
const currentTaskId = ref<number | null>(null)

// 表单数据
const taskForm = reactive<TaskForm>({
  name: '',
  keywords: [],
  platforms: []
})

// 表单验证规则
const formRules: FormRules = {
  name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }],
  keywords: [{ required: true, message: '请添加至少一个关键词', trigger: 'change' }],
  platforms: [{ required: true, message: '请选择至少一个平台', trigger: 'change' }]
}

// 平台名称映射（只支持小红书、抖音、快手）
const platformNameMap: Record<string, string> = {
  xiaohongshu: '小红书',
  douyin: '抖音',
  kuaishou: '快手'
}

// 平台标签类型
const platformTagTypeMap: Record<string, string> = {
  xiaohongshu: 'danger',
  douyin: '',
  kuaishou: 'warning'
}

const getPlatformName = (key: string) => platformNameMap[key] || key
const getPlatformTagType = (key: string) => platformTagTypeMap[key] || ''

// 获取任务列表
const fetchTasks = async () => {
  loading.value = true
  try {
    const res = await getTasks({
      page: pagination.page,
      page_size: pagination.pageSize
    })
    tasks.value = res.items
    pagination.total = res.total
  } catch (error) {
    console.error('获取任务列表失败:', error)
  } finally {
    loading.value = false
  }
}

// 显示创建对话框
const showCreateDialog = () => {
  isEdit.value = false
  currentTaskId.value = null
  taskForm.name = ''
  taskForm.keywords = []
  taskForm.platforms = []
  dialogVisible.value = true
}

// 编辑任务
const editTask = (task: Task) => {
  isEdit.value = true
  currentTaskId.value = task.id
  taskForm.name = task.name
  taskForm.keywords = [...task.keywords]
  taskForm.platforms = [...task.platforms]
  dialogVisible.value = true
}

// 提交表单
const submitForm = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return

    submitting.value = true
    try {
      if (isEdit.value && currentTaskId.value) {
        await updateTask(currentTaskId.value, taskForm)
        ElMessage.success('任务更新成功')
      } else {
        await createTask(taskForm)
        ElMessage.success('任务创建成功')
      }
      dialogVisible.value = false
      fetchTasks()
    } catch (error) {
      console.error('提交失败:', error)
      ElMessage.error('操作失败')
    } finally {
      submitting.value = false
    }
  })
}

// 删除任务
const deleteTask = async (task: Task) => {
  try {
    await ElMessageBox.confirm(`确定要删除任务「${task.name}」吗？`, '确认删除', {
      type: 'warning'
    })
    await deleteTaskApi(task.id)
    ElMessage.success('删除成功')
    fetchTasks()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
    }
  }
}

// 执行任务
const runTask = async (task: Task) => {
  try {
    await runTaskApi(task.id)
    ElMessage.success('任务已开始执行')
    fetchTasks()
  } catch (error) {
    console.error('执行失败:', error)
    ElMessage.error('执行失败')
  }
}

// 停止任务
const stopTask = async (task: Task) => {
  try {
    await stopTaskApi(task.id)
    ElMessage.success('任务已停止')
    fetchTasks()
  } catch (error) {
    console.error('停止失败:', error)
    ElMessage.error('停止失败')
  }
}

onMounted(() => {
  fetchTasks()
})
</script>

<style lang="scss" scoped>
.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
}
</style>
