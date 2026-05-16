<template>
  <div class="dashboard">
    <el-row :gutter="20">
      <!-- 统计卡片 -->
      <el-col :xs="24" :sm="12" :md="6" v-for="stat in statistics" :key="stat.title">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" :style="{ backgroundColor: stat.color }">
            <el-icon :size="24">
              <component :is="stat.icon" />
            </el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stat.value }}</div>
            <div class="stat-title">{{ stat.title }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" class="mt-4">
      <!-- 待处理送货单 -->
      <el-col :xs="24" :lg="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>待处理送货单</span>
              <el-button type="primary" link @click="$router.push('/delivery-orders')">
                查看更多
              </el-button>
            </div>
          </template>
          <el-table :data="pendingDeliveryOrders" stripe style="width: 100%">
            <el-table-column prop="order_no" label="单号" width="140">
              <template #default="{ row }">
                <span class="code-link">{{ row.order_no }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="customer.name" label="客户">
              <template #default="{ row }">
                <span class="field-strong">{{ row.customer?.name || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="order_date" label="日期" width="100" />
            <el-table-column prop="total_amount" label="金额" width="100" align="right">
              <template #default="{ row }">
                <span class="amount">¥{{ row.total_amount }}</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="80" align="center">
              <template #default="{ row }">
                <el-button type="primary" link size="small" @click="viewDeliveryOrder(row)">
                  查看
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <!-- 低库存预警 -->
      <el-col :xs="24" :lg="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>低库存预警</span>
              <el-button type="primary" link @click="$router.push('/inventory')">
                查看更多
              </el-button>
            </div>
          </template>
          <el-table :data="lowStockItems" stripe style="width: 100%">
            <el-table-column prop="product.code" label="产品编码" width="120">
              <template #default="{ row }">
                <span class="code-link">{{ row.product?.code || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="product.name" label="产品名称">
              <template #default="{ row }">
                <span class="field-strong">{{ row.product?.name || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="quantity" label="当前库存" width="100" align="center">
              <template #default="{ row }">
                <el-tag type="danger" effect="light">{{ row.quantity }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="min_quantity" label="最低库存" width="100" align="center" />
            <el-table-column label="操作" width="80" align="center">
              <template #default="{ row }">
                <el-button type="primary" link size="small" @click="viewProduct(row)">
                  补货
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import {
  User,
  Goods,
  Document,
  Money,
} from '@element-plus/icons-vue'
import type { DeliveryOrder, Inventory } from '@/types'
import { getDeliveryOrders } from '@/api/deliveryOrders'
import { getLowStock } from '@/api/inventory'

const router = useRouter()

// 统计数据
const statistics = ref([
  { title: '客户总数', value: '128', icon: User, color: '#409EFF' },
  { title: '产品总数', value: '256', icon: Goods, color: '#67C23A' },
  { title: '本月送货单', value: '86', icon: Document, color: '#E6A23C' },
  { title: '本月销售额', value: '¥128,560', icon: Money, color: '#F56C6C' },
])

// 待处理送货单
const pendingDeliveryOrders = ref<DeliveryOrder[]>([])

// 低库存预警
const lowStockItems = ref<Inventory[]>([])

// 获取仪表盘数据
const fetchDashboardData = async () => {
  try {
    // 获取待处理的送货单（草稿状态）
    const deliveryRes = await getDeliveryOrders({ status: 'draft', size: 5 })
    pendingDeliveryOrders.value = deliveryRes.items

    // 获取低库存预警
    const lowStockRes = await getLowStock()
    lowStockItems.value = lowStockRes.slice(0, 5)
  } catch (error) {
    console.error('Failed to fetch dashboard data:', error)
  }
}

// 查看送货单详情
const viewDeliveryOrder = (row: DeliveryOrder) => {
  router.push(`/delivery-orders/${row.id}`)
}

// 查看产品详情
const viewProduct = (row: Inventory) => {
  router.push(`/products/${row.product_id}`)
}

onMounted(() => {
  fetchDashboardData()
})
</script>

<style scoped lang="scss">
.dashboard {
  .mt-4 {
    margin-top: 20px;
  }
}

.stat-card {
  margin-bottom: 20px;

  :deep(.el-card__body) {
    display: flex;
    align-items: center;
    padding: 20px;
  }

  .stat-icon {
    width: 60px;
    height: 60px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #fff;
    margin-right: 15px;
  }

  .stat-info {
    .stat-value {
      font-size: 24px;
      font-weight: bold;
      color: #303133;
      margin-bottom: 5px;
    }

    .stat-title {
      font-size: 14px;
      color: #909399;
    }
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;

  span {
    color: #111827;
    font-weight: 700;
  }
}
</style>
