<template>
  <el-container class="main-layout">
    <!-- 侧边栏 -->
    <el-aside :width="isCollapse ? '64px' : '200px'" class="sidebar">
      <div class="logo">
        <span v-if="!isCollapse">五金进销存</span>
        <span v-else>五</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapse"
        :collapse-transition="false"
        router
        background-color="#1f2937"
        text-color="#cbd5e1"
        active-text-color="#ffffff"
      >
        <el-menu-item index="/dashboard">
          <el-icon><HomeFilled /></el-icon>
          <template #title>仪表盘</template>
        </el-menu-item>

        <el-sub-menu index="/sales">
          <template #title>
            <el-icon><Document /></el-icon>
            <span>销售管理</span>
          </template>
          <el-menu-item index="/delivery-orders">送货单管理</el-menu-item>
          <el-menu-item index="/statements">对账单管理</el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="/master">
          <template #title>
            <el-icon><Goods /></el-icon>
            <span>基础数据</span>
          </template>
          <el-menu-item index="/customers">客户管理</el-menu-item>
          <el-menu-item index="/suppliers">供应商管理</el-menu-item>
          <el-menu-item index="/products">产品管理</el-menu-item>
          <el-menu-item index="/inventory">库存管理</el-menu-item>
        </el-sub-menu>

        <el-menu-item index="/ledger">
          <el-icon><Money /></el-icon>
          <template #title>分类账</template>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <!-- 主内容区 -->
    <el-container>
      <!-- 顶部导航 -->
      <el-header class="header">
        <div class="header-left">
          <el-icon class="collapse-btn" @click="toggleCollapse">
            <Fold v-if="!isCollapse" />
            <Expand v-else />
          </el-icon>
          <breadcrumb />
        </div>
        <div class="header-right">
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              {{ userStore.user?.full_name || userStore.user?.username }}
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人资料</el-dropdown-item>
                <el-dropdown-item command="settings">系统设置</el-dropdown-item>
                <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 内容区 -->
      <el-main class="main-content">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import {
  Document,
  Goods,
  Money,
  Fold,
  Expand,
  ArrowDown,
  HomeFilled,
} from '@element-plus/icons-vue'
import Breadcrumb from '@/components/Breadcrumb.vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

// 侧边栏折叠状态
const isCollapse = ref(false)

// 当前激活的菜单
const activeMenu = computed(() => route.path)

// 切换侧边栏
const toggleCollapse = () => {
  isCollapse.value = !isCollapse.value
}

// 处理下拉菜单命令
const handleCommand = (command: string) => {
  switch (command) {
    case 'profile':
      // TODO: 跳转到个人资料页
      break
    case 'settings':
      // TODO: 跳转到系统设置页
      break
    case 'logout':
      handleLogout()
      break
  }
}

// 退出登录
const handleLogout = async () => {
  try {
    await userStore.logout()
    router.push('/login')
  } catch (error) {
    console.error('Logout failed:', error)
  }
}
</script>

<style scoped lang="scss">
.main-layout {
  height: 100vh;
}

.sidebar {
  background: #1f2937;
  transition: width 0.3s;
  box-shadow: 1px 0 0 rgba(255, 255, 255, 0.06);

  .logo {
    height: 64px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #fff;
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 0;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);

    img {
      height: 40px;
    }
  }

  :deep(.el-menu) {
    border-right: none;
    background-color: transparent;
  }

  :deep(.el-menu-item),
  :deep(.el-sub-menu__title) {
    height: 48px;
    margin: 4px 8px;
    border-radius: 6px;
  }

  :deep(.el-menu-item.is-active) {
    background: rgba(64, 158, 255, 0.14);
    color: #ffffff;
    font-weight: 700;
  }
}

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background-color: #fff;
  height: 64px;
  border-bottom: 1px solid #e5eaf3;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
  padding: 0 24px;

  .header-left {
    display: flex;
    align-items: center;
    min-width: 0;

    .collapse-btn {
      font-size: 20px;
      cursor: pointer;
      margin-right: 16px;
      color: #475569;
      transition: color 0.2s ease, transform 0.2s ease;

      &:hover {
        color: #2563eb;
        transform: translateX(1px);
      }
    }
  }

  .header-right {
    .user-info {
      display: flex;
      align-items: center;
      cursor: pointer;
      min-height: 36px;
      padding: 0 10px;
      border-radius: 6px;
      color: #475569;
      transition: background-color 0.2s ease, color 0.2s ease;

      &:hover {
        color: #2563eb;
        background: #eff6ff;
      }

      .el-icon {
        margin-left: 5px;
      }
    }
  }
}

.main-content {
  background:
    linear-gradient(180deg, rgba(248, 250, 252, 0.86) 0%, rgba(244, 246, 250, 0.96) 120px),
    #f4f6fa;
  padding: 24px;
  overflow-y: auto;
}

// 页面切换动画
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
