<template>
  <div class="delivery-order-detail">
    <!-- 返回按钮和标题 -->
    <div class="page-header">
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>返回
      </el-button>
      <h2>送货单详情</h2>
      <div class="header-actions">
        <el-button v-if="canEdit" type="primary" @click="handleEdit">
          编辑
        </el-button>
        <el-button v-if="canConfirm" type="warning" @click="handleConfirm">
          确认
        </el-button>
        <el-button v-if="canExport" type="success" @click="handleExport">
          <el-icon><Download /></el-icon>导出明细
        </el-button>
        <el-button v-if="canCancel" type="danger" @click="handleCancel">
          取消
        </el-button>
      </div>
    </div>

    <!-- 加载中 -->
    <el-skeleton :rows="10" animated v-if="loading" />

    <!-- 详情内容 -->
    <template v-else>
      <!-- 基本信息卡片 -->
      <el-card class="detail-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span>基本信息</span>
            <el-tag :type="getStatusType(order.status)" size="large">
              {{ getStatusLabel(order.status) }}
            </el-tag>
          </div>
        </template>
        <el-descriptions :column="3" border>
          <el-descriptions-item label="送货单号">{{ order.order_no }}</el-descriptions-item>
          <el-descriptions-item label="客户名称">{{ order.customer?.name }}</el-descriptions-item>
          <el-descriptions-item label="联系人">{{ order.customer?.contact_person || '-' }}</el-descriptions-item>
          <el-descriptions-item label="联系电话">{{ order.customer?.phone }}</el-descriptions-item>
          <el-descriptions-item label="下单日期">{{ order.order_date }}</el-descriptions-item>
          <el-descriptions-item label="送货日期">{{ order.delivery_date || '-' }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ formatDateTime(order.created_at) }}</el-descriptions-item>
          <el-descriptions-item label="更新时间">{{ formatDateTime(order.updated_at) }}</el-descriptions-item>
          <el-descriptions-item label="备注" :span="3">{{ order.remark || '-' }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 送货明细卡片 -->
      <el-card class="detail-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span>送货明细</span>
            <el-tag type="info">共 {{ order.items?.length || 0 }} 项</el-tag>
          </div>
        </template>
        <el-table :data="order.items" stripe border>
          <el-table-column type="index" width="50" />
          <el-table-column label="产品编码" width="120">
            <template #default="{ row }">{{ row.product?.product_code || row.product?.code || '-' }}</template>
          </el-table-column>
          <el-table-column label="产品名称" min-width="150">
            <template #default="{ row }">{{ row.product?.name || '-' }}</template>
          </el-table-column>
          <el-table-column label="规格" width="120">
            <template #default="{ row }">{{ row.product?.specification || '-' }}</template>
          </el-table-column>
          <el-table-column label="单位" width="80">
            <template #default="{ row }">{{ row.product?.unit || '-' }}</template>
          </el-table-column>
          <el-table-column prop="quantity" label="数量" width="100" align="center" />
          <el-table-column prop="unit_price" label="单价" width="100" align="right">
            <template #default="{ row }">
              ¥{{ row.unit_price }}
            </template>
          </el-table-column>
          <el-table-column prop="amount" label="小计" width="100" align="right">
            <template #default="{ row }">
              ¥{{ row.amount }}
            </template>
          </el-table-column>
          <el-table-column prop="remark" label="备注" min-width="120" show-overflow-tooltip />
        </el-table>
        <div class="summary">
          <div class="summary-item">
            <span class="label">合计金额：</span>
            <span class="value">¥{{ order.total_amount }}</span>
          </div>
        </div>
      </el-card>

      <!-- 操作记录 -->
      <el-card class="detail-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span>操作记录</span>
          </div>
        </template>
        <el-timeline>
          <el-timeline-item
            v-for="(activity, index) in activities"
            :key="index"
            :type="activity.type"
            :timestamp="activity.timestamp"
          >
            {{ activity.content }}
          </el-timeline-item>
        </el-timeline>
      </el-card>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft, Download } from '@element-plus/icons-vue'
import type { DeliveryOrder } from '@/types'
import { getDeliveryOrder, cancelDeliveryOrder, exportDeliveryOrderExcel } from '@/api/deliveryOrders'
import { formatDateTime } from '@/utils/dateTime'

const route = useRoute()
const router = useRouter()

// 订单ID
const orderId = computed(() => Number(route.params.orderId))

// 加载状态
const loading = ref(false)

// 送货单数据
const order = ref<DeliveryOrder>({} as DeliveryOrder)

// 操作记录（模拟数据）
const activities = ref([
  { content: '创建送货单', timestamp: '2024-01-15 10:30:00', type: 'primary' }
])

// 计算属性：权限控制
const canEdit = computed(() => ['draft', 'delivered'].includes(order.value.status))
const canConfirm = computed(() => order.value.status === 'delivered')
const canCancel = computed(() => ['draft', 'delivered'].includes(order.value.status))
const canExport = computed(() => ['delivered', 'confirmed', 'reconciled'].includes(order.value.status))

// 获取状态类型
const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    draft: 'info',
    delivered: 'warning',
    confirmed: 'success',
    cancelled: 'danger'
  }
  return map[status] || 'info'
}

// 获取状态标签
const getStatusLabel = (status: string) => {
  const map: Record<string, string> = {
    draft: '未送出',
    delivered: '待确认',
    confirmed: '已确认',
    cancelled: '已取消'
  }
  return map[status] || status
}

// 获取送货单详情
const fetchOrderDetail = async () => {
  if (!orderId.value) return

  loading.value = true
  try {
    const res = await getDeliveryOrder(orderId.value)
    order.value = res
  } catch (error) {
    console.error('Failed to fetch order detail:', error)
    ElMessage.error('获取送货单详情失败')
  } finally {
    loading.value = false
  }
}

// 返回列表
const goBack = () => {
  router.push('/delivery-orders')
}

// 编辑
const handleEdit = () => {
  router.push(`/delivery-orders/${order.value.id}/edit`)
}

// 确认
const handleConfirm = async () => {
  router.push(`/delivery-orders/${order.value.id}/edit?confirm=1`)
}

const downloadBlob = (blob: Blob, filename: string) => {
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  window.URL.revokeObjectURL(url)
}

const handleExport = async () => {
  if (!order.value.id) {
    ElMessage.error('送货单ID无效，无法导出')
    return
  }

  try {
    const blob = await exportDeliveryOrderExcel(order.value.id)
    downloadBlob(blob, `送货单_${order.value.order_no || ''}.xlsx`)
    ElMessage.success('导出成功')
  } catch (error) {
    console.error('Failed to export delivery order:', error)
    ElMessage.error('导出失败')
  }
}

// 取消
const handleCancel = async () => {
  try {
    await ElMessageBox.confirm('确定要取消此送货单吗？', '确认取消', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await cancelDeliveryOrder(order.value.id)
    ElMessage.success('取消成功')
    fetchOrderDetail()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to cancel order:', error)
      ElMessage.error('取消失败')
    }
  }
}

onMounted(() => {
  fetchOrderDetail()
})
</script>

<style scoped lang="scss">
.delivery-order-detail {
  .page-header {
    display: flex;
    align-items: center;
    margin-bottom: 20px;
    gap: 20px;

    h2 {
      margin: 0;
      font-size: 20px;
      font-weight: 600;
      flex: 1;
    }

    .header-actions {
      display: flex;
      gap: 10px;
    }
  }

  .detail-card {
    margin-bottom: 20px;

    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .summary {
      display: flex;
      justify-content: flex-end;
      padding: 15px;
      background-color: #f5f7fa;
      margin-top: 15px;

      .summary-item {
        .label {
          font-size: 14px;
          color: #606266;
        }

        .value {
          font-size: 20px;
          font-weight: bold;
          color: #f56c6c;
          margin-left: 10px;
        }
      }
    }
  }
}
</style>
