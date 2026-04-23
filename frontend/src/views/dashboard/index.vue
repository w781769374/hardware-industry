<template>
  <div class="dashboard-page">
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card class="stats-card" shadow="hover">
          <div class="stats-content">
            <div class="stats-icon" style="background-color: #409eff;">
              <el-icon><User /></el-icon>
            </div>
            <div class="stats-info">
              <div class="stats-number">{{ stats.customer_count }}</div>
              <div class="stats-label">客户数量</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card class="stats-card" shadow="hover">
          <div class="stats-content">
            <div class="stats-icon" style="background-color: #67c23a;">
              <el-icon><Box /></el-icon>
            </div>
            <div class="stats-info">
              <div class="stats-number">{{ stats.product_count }}</div>
              <div class="stats-label">产品数量</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card class="stats-card" shadow="hover">
          <div class="stats-content">
            <div class="stats-icon" style="background-color: #e6a23c;">
              <el-icon><Document /></el-icon>
            </div>
            <div class="stats-info">
              <div class="stats-number">{{ stats.order_count }}</div>
              <div class="stats-label">今日订单</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card class="stats-card" shadow="hover">
          <div class="stats-content">
            <div class="stats-icon" style="background-color: #f56c6c;">
              <el-icon><Money /></el-icon>
            </div>
            <div class="stats-info">
              <div class="stats-number">¥{{ formatMoney(stats.total_amount) }}</div>
              <div class="stats-label">本月金额</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 图表区域 -->
    <el-row :gutter="20" class="chart-row">
      <el-col :xs="24" :lg="16">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>月度销售统计</span>
            </div>
          </template>
          <div class="chart-placeholder">
            <div class="chart-content">
              <el-empty description="图表功能开发中" />
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="8">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>最近订单</span>
              <el-link type="primary" :underline="false" @click="$router.push('/delivery-orders')">
                查看更多
              </el-link>
            </div>
          </template>
          <div class="recent-orders">
            <div v-for="order in recentOrders" :key="order.id" class="order-item">
              <div class="order-info">
                <div class="order-no">{{ order.order_no }}</div>
                <div class="order-customer">{{ order.customer_name }}</div>
              </div>
              <div class="order-amount">¥{{ formatMoney(order.total_amount) }}</div>
            </div>
            <el-empty v-if="recentOrders.length === 0" description="暂无订单" />
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { User, Box, Document, Money } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

// 统计数据
const stats = ref({
  customer_count: 0,
  product_count: 0,
  order_count: 0,
  total_amount: 0
})

// 最近订单
const recentOrders = ref<any[]>([])

// 格式化金额
const formatMoney = (amount: number) => {
  if (!amount) return '0.00'
  return amount.toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ',')
}

// 获取统计数据
const fetchStats = async () => {
  try {
    // 模拟API调用
    await new Promise(resolve => setTimeout(resolve, 500))

    // 模拟数据
    stats.value = {
      customer_count: 128,
      product_count: 256,
      order_count: 18,
      total_amount: 128500.00
    }
  } catch (error) {
    ElMessage.error('获取统计数据失败')
  }
}

// 获取最近订单
const fetchRecentOrders = async () => {
  try {
    // 模拟API调用
    await new Promise(resolve => setTimeout(resolve, 500))

    // 模拟数据
    recentOrders.value = [
      { id: 1, order_no: 'DO20240101001', customer_name: '张三五金店', total_amount: 5000.00 },
      { id: 2, order_no: 'DO20240101002', customer_name: '李四建材行', total_amount: 8000.00 },
      { id: 3, order_no: 'DO20240101003', customer_name: '王五装修队', total_amount: 3500.00 },
    ]
  } catch (error) {
    ElMessage.error('获取最近订单失败')
  }
}

onMounted(() => {
  fetchStats()
  fetchRecentOrders()
})
</script>

<style scoped lang="scss">
.dashboard-page {
  .stats-row {
    margin-bottom: 20px;
  }

  .stats-card {
    .stats-content {
      display: flex;
      align-items: center;
    }

    .stats-icon {
      width: 60px;
      height: 60px;
      border-radius: 8px;
      display: flex;
      align-items: center;
      justify-content: center;
      margin-right: 15px;

      .el-icon {
        font-size: 28px;
        color: #fff;
      }
    }

    .stats-info {
      flex: 1;

      .stats-number {
        font-size: 24px;
        font-weight: 600;
        color: #303133;
        margin-bottom: 5px;
      }

      .stats-label {
        font-size: 14px;
        color: #909399;
      }
    }
  }

  .chart-row {
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .chart-placeholder {
      height: 300px;
      display: flex;
      align-items: center;
      justify-content: center;

      .chart-content {
        width: 100%;
      }
    }

    .recent-orders {
      .order-item {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 12px 0;
        border-bottom: 1px solid #ebeef5;

        &:last-child {
          border-bottom: none;
        }

        .order-info {
          flex: 1;

          .order-no {
            font-size: 14px;
            font-weight: 500;
            color: #303133;
            margin-bottom: 4px;
          }

          .order-customer {
            font-size: 12px;
            color: #909399;
          }
        }

        .order-amount {
          font-size: 14px;
          font-weight: 500;
          color: #f56c6c;
        }
      }
    }
  }
}
</style>
