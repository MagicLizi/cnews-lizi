<template>
  <el-config-provider :locale="zhCn">
    <div class="app-container">
      <!-- 侧边栏 -->
      <aside class="sidebar">
        <div class="logo">
          <h1>CNews</h1>
          <span>舆情监控系统</span>
        </div>
        <el-menu
          :default-active="activeMenu"
          class="sidebar-menu"
          router
        >
          <el-menu-item index="/">
            <el-icon><Monitor /></el-icon>
            <span>仪表盘</span>
          </el-menu-item>
          <el-menu-item index="/tasks">
            <el-icon><List /></el-icon>
            <span>任务管理</span>
          </el-menu-item>
          <el-menu-item index="/crawler">
            <el-icon><Download /></el-icon>
            <span>数据采集</span>
          </el-menu-item>
          <el-menu-item index="/data">
            <el-icon><DataAnalysis /></el-icon>
            <span>数据中心</span>
          </el-menu-item>
          <el-menu-item index="/accounts">
            <el-icon><User /></el-icon>
            <span>账号管理</span>
          </el-menu-item>
          <el-menu-item index="/settings">
            <el-icon><Setting /></el-icon>
            <span>系统设置</span>
          </el-menu-item>
        </el-menu>
      </aside>

      <!-- 主内容区 -->
      <main class="main-content">
        <router-view v-slot="{ Component }">
          <keep-alive :include="['DataCrawler', 'XhsCrawler', 'DouyinCrawler', 'KuaishouCrawler', 'AccountManagement']">
            <component :is="Component" />
          </keep-alive>
        </router-view>
      </main>
    </div>
  </el-config-provider>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'
import { Monitor, List, DataAnalysis, User, Setting, Download } from '@element-plus/icons-vue'

const route = useRoute()

// 当前激活的菜单项
const activeMenu = computed(() => route.path)
</script>

<style lang="scss">
.app-container {
  display: flex;
  min-height: 100vh;
  background-color: #f5f7fa;
}

.sidebar {
  width: 220px;
  background-color: #304156;
  color: #fff;
  flex-shrink: 0;

  .logo {
    padding: 20px;
    text-align: center;
    border-bottom: 1px solid rgba(255, 255, 255, 0.1);

    h1 {
      margin: 0;
      font-size: 24px;
      font-weight: bold;
      color: #409eff;
    }

    span {
      font-size: 12px;
      color: #909399;
    }
  }

  .sidebar-menu {
    border-right: none;
    background-color: transparent;

    .el-menu-item {
      color: #bfcbd9;

      &:hover {
        background-color: #263445;
      }

      &.is-active {
        background-color: #409eff;
        color: #fff;
      }
    }

    // 子菜单样式
    .el-sub-menu {
      .el-sub-menu__title {
        color: #bfcbd9;

        &:hover {
          background-color: #263445;
        }
      }

      // 子菜单弹出层样式
      .el-menu {
        background-color: #1f2d3d;

        .el-menu-item {
          color: #bfcbd9;

          &:hover {
            background-color: #263445;
          }

          &.is-active {
            background-color: #409eff;
            color: #fff;
          }
        }
      }
    }
  }
}

.main-content {
  flex: 1;
  padding: 20px;
  overflow-y: auto;
}

// 全局样式 - 子菜单弹出层（挂载在 body 上）
.el-menu--popup {
  background-color: #1f2d3d !important;

  .el-menu-item {
    color: #bfcbd9 !important;

    &:hover {
      background-color: #263445 !important;
    }

    &.is-active {
      background-color: #409eff !important;
      color: #fff !important;
    }
  }
}
</style>
