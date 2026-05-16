<template>
  <div class="statement-detail">
    <!-- 返回按钮和标题 -->
    <div class="page-header">
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>返回
      </el-button>
      <h2>对账单详情</h2>
      <div class="header-actions">
        <el-button v-if="canEdit" type="primary" @click="handleEdit">
          编辑
        </el-button>
        <el-button v-if="canExport" type="success" @click="handleExport">
          <el-icon><Download /></el-icon>导出Excel
        </el-button>
        <el-button v-if="canConfirm" type="warning" @click="handleConfirm">
          确认
        </el-button>
        <el-button v-if="canSend" type="primary" @click="handleSend">
          发送
        </el-button>
        <el-button v-if="canSettle" type="success" @click="handleSettle">
          结算
        </el-button>
        <el-button v-if="canDelete" type="danger" @click="handleDelete">
          删除
        </el-button>
      </div>
    </div>

    <!-- 加载中 -->
    <el-skeleton :rows="10" animated v-if="loading" />

    <!-- 详情内容 -->
    <template v-else-if="statement">
      <!-- 基本信息卡片 -->
      <el-card class="detail-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span>基本信息</span>
            <el-tag :type="getStatusType(statement.status)" size="large">
              {{ getStatusLabel(statement.status) }}
            </el-tag>
          </div>
        </template>
        <el-descriptions :column="3" border>
          <el-descriptions-item label="对账单号">{{ statement.statement_no }}</el-descriptions-item>
          <el-descriptions-item label="客户名称">{{ statement.customer?.name }}</el-descriptions-item>
          <el-descriptions-item label="联系人">{{ statement.customer?.contact_person || '-' }}</el-descriptions-item>
          <el-descriptions-item label="联系电话">{{ statement.customer?.phone || '-' }}</el-descriptions-item>
          <el-descriptions-item label="对账期间">
            {{ formatDate(statement.period_start) }} 至 {{ formatDate(statement.period_end) }}
          </el-descriptions-item>
          <el-descriptions-item label="送货单数量">{{ statement.delivery_count || 0 }} 张</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 金额信息卡片 -->
      <el-card class="detail-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span>金额明细</span>
          </div>
        </template>
        <el-row :gutter="20" class="amount-row">
          <el-col :span="4">
            <div class="amount-item">
              <div class="amount-label">期初欠款</div>
              <div class="amount-value">¥{{ formatMoney(statement.opening_balance) }}</div>
            </div>
          </el-col>
          <el-col :span="1" class="operator">+</el-col>
          <el-col :span="4">
            <div class="amount-item">
              <div class="amount-label">本期发生</div>
              <div class="amount-value highlight">¥{{ formatMoney(statement.current_amount) }}</div>
            </div>
          </el-col>
          <el-col :span="1" class="operator">=</el-col>
          <el-col :span="4">
            <div class="amount-item">
              <div class="amount-label">应收合计</div>
              <div class="amount-value warning">¥{{ formatMoney(statement.total_receivable) }}</div>
            </div>
          </el-col>
          <el-col :span="1" class="operator">-</el-col>
          <el-col :span="4">
            <div class="amount-item">
              <div class="amount-label">已收金额</div>
              <div class="amount-value success">¥{{ formatMoney(statement.received_amount || 0) }}</div>
            </div>
          </el-col>
          <el-col :span="1" class="operator">=</el-col>
          <el-col :span="4">
            <div class="amount-item">
              <div class="amount-label">期末欠款</div>
              <div class="amount-value danger">¥{{ formatMoney(statement.closing_balance) }}</div>
            </div>
          </el-col>
        </el-row>
      </el-card>

      <!-- 送货单明细卡片 -->
      <el-card class="detail-card" shadow="hover" v-if="deliveryOrders.length > 0">
        <template #header>
          <div class="card-header">
            <span>送货单明细</span>
            <el-tag type="info">共 {{ deliveryOrders.length }} 张</el-tag>
          </div>
        </template>
        <el-table :data="deliveryOrders" stripe border>
          <el-table-column type="index" width="50" />
          <el-table-column prop="order_no" label="送货单号" width="140" />
          <el-table-column prop="order_date" label="送货日期" width="100" />
          <el-table-column prop="total_amount" label="金额" width="120" align="right">
            <template #default="{ row }">
              ¥{{ formatMoney(row.total_amount) }}
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="getDeliveryOrderStatusType(row.status)" size="small">
                {{ getDeliveryOrderStatusLabel(row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="remark" label="备注" min-width="150" show-overflow-tooltip />
        </el-table>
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
import type { Statement, DeliveryOrder } from '@/types'
import { getStatement, confirmStatement, sendStatement, settleStatement, deleteStatement, exportStatementExcel } from '@/api/statements'
import { getDeliveryOrders } from '@/api/deliveryOrders'
import { formatDate, formatDateTime } from '@/utils/dateTime'

const route = useRoute()
const router = useRouter()
const statementId = computed(() => Number(route.params.statementId))

// 数据
const loading = ref(false)
const statement = ref<Statement | null>(null)
const deliveryOrders = ref<DeliveryOrder[]>([])
const activeStatementId = computed(() => {
  if (statement.value?.id) return statement.value.id
  return Number.isFinite(statementId.value) && statementId.value > 0 ? statementId.value : undefined
})

// 计算属性 - 权限控制
const canEdit = computed(() => statement.value?.status === 'draft')
const canDelete = computed(() => ['draft', 'confirmed'].includes(statement.value?.status || ''))
const canConfirm = computed(() => statement.value?.status === 'draft')
const canSend = computed(() => statement.value?.status === 'confirmed')
const canSettle = computed(() => statement.value?.status === 'sent')
const canExport = computed(() => true)

// 操作记录
const activities = computed(() => {
  const acts: any[] = []
  if (statement.value) {
    acts.push({
      content: `创建对账单 - ${statement.value.statement_no}`,
      timestamp: formatDateTime(statement.value.created_at),
      type: 'primary'
    })
    if (statement.value.confirmed_at) {
      acts.push({
        content: `确认对账单 - 操作人: ${statement.value.confirmed_by || '未知'}`,
        timestamp: formatDateTime(statement.value.confirmed_at),
        type: 'warning'
      })
    }
  }
  return acts.reverse()
})

// 获取对账单详情
const fetchStatementDetail = async () => {
  const id = activeStatementId.value
  if (!id) {
    router.replace('/statements')
    return
  }

  loading.value = true
  try {
    const res = await getStatement(id)
    statement.value = res

    // 获取关联的送货单
    await fetchRelatedDeliveryOrders()
  } catch (error: any) {
    ElMessage.error(error.message || '获取对账单详情失败')
  } finally {
    loading.value = false
  }
}

// 获取关联的送货单
const fetchRelatedDeliveryOrders = async () => {
  if (!statement.value) return

  try {
    const res = await getDeliveryOrders({
      customer_id: statement.value.customer_id,
      start_date: statement.value.period_start,
      end_date: statement.value.period_end,
      size: 100
    })
    deliveryOrders.value = res.items || []
  } catch (error) {
    console.error('Failed to fetch delivery orders:', error)
  }
}

// 状态相关方法
const getStatusType = (status?: string) => {
  const map: Record<string, string> = {
    draft: 'info',
    confirmed: 'warning',
    sent: 'primary',
    settled: 'success'
  }
  return map[status || ''] || 'info'
}

const getStatusLabel = (status?: string) => {
  const map: Record<string, string> = {
    draft: '草稿',
    confirmed: '已确认',
    sent: '已发送',
    settled: '已结算'
  }
  return map[status || ''] || status
}

const getDeliveryOrderStatusType = (status?: string) => {
  const map: Record<string, string> = {
    draft: 'info',
    submitted: 'warning',
    confirmed: 'success',
    reconciled: 'primary',
    cancelled: 'danger'
  }
  return map[status || ''] || 'info'
}

const getDeliveryOrderStatusLabel = (status?: string) => {
  const map: Record<string, string> = {
    draft: '草稿',
    submitted: '已送出',
    confirmed: '已确认',
    reconciled: '已对账',
    cancelled: '已取消'
  }
  return map[status || ''] || status
}

// 格式化方法
const formatMoney = (amount?: number) => {
  if (amount === undefined || amount === null) return '0.00'
  return amount.toFixed(2)
}

// 事件处理
const goBack = () => {
  router.push('/statements')
}

const handleEdit = () => {
  const id = activeStatementId.value
  if (!id) {
    ElMessage.error('对账单ID无效，无法编辑')
    router.push('/statements')
    return
  }
  router.push(`/statements/${id}/edit`)
}

/*
const handleView = () => {
  // 查看功能已在当前页
}

*/
const handleExport = async () => {
  const id = activeStatementId.value
  if (!id) {
    ElMessage.error('对账单ID无效，无法导出')
    return
  }

  try {
    const blob = await exportStatementExcel(id)
    // 创建下载链接
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    // 从响应头或文件名生成
    const filename = `对账单_${statement.value?.statement_no || ''}_${statement.value?.customer?.name || ''}.xlsx`
    link.download = filename
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (error: any) {
    console.error('Failed to export statement:', error)
    ElMessage.error('导出失败')
  }
}

const handleConfirm = async () => {
  const id = activeStatementId.value
  if (!id) {
    ElMessage.error('对账单ID无效，无法确认')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要确认对账单 "${statement.value?.statement_no}" 吗？`,
      '确认对账单',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await confirmStatement(id)
    ElMessage.success('确认成功')
    fetchStatementDetail()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to confirm statement:', error)
      ElMessage.error('确认失败')
    }
  }
}

const handleSend = async () => {
  const id = activeStatementId.value
  if (!id) {
    ElMessage.error('对账单ID无效，无法发送')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要发送对账单 "${statement.value?.statement_no}" 给客户吗？`,
      '发送对账单',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await sendStatement(id)
    ElMessage.success('发送成功')
    fetchStatementDetail()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to send statement:', error)
      ElMessage.error('发送失败')
    }
  }
}

const handleSettle = async () => {
  const id = activeStatementId.value
  if (!id) {
    ElMessage.error('对账单ID无效，无法结算')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要结算对账单 "${statement.value?.statement_no}" 吗？结算后单据将完成。`,
      '结算对账单',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await settleStatement(id)
    ElMessage.success('结算成功')
    fetchStatementDetail()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to settle statement:', error)
      ElMessage.error('结算失败')
    }
  }
}

const handleDelete = async () => {
  const id = activeStatementId.value
  if (!id) {
    ElMessage.error('对账单ID无效，无法删除')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要删除对账单 "${statement.value?.statement_no}" 吗？此操作不可恢复。`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await deleteStatement(id)
    ElMessage.success('删除成功')
    router.push('/statements')
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to delete statement:', error)
      ElMessage.error('删除失败')
    }
  }
}

onMounted(() => {
  fetchStatementDetail()
})
</script>

<style scoped lang="scss">
.statement-detail {
  .page-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;

    h2 {
      margin: 0;
      font-size: 20px;
      font-weight: 600;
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
  }

  .amount-row {
    display: flex;
    align-items: center;

    .operator {
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 20px;
      font-weight: bold;
      color: #909399;
    }

    .amount-item {
      text-align: center;
      padding: 15px;
      background: #f5f7fa;
      border-radius: 4px;

      .amount-label {
        font-size: 14px;
        color: #606266;
        margin-bottom: 8px;
      }

      .amount-value {
        font-size: 20px;
        font-weight: bold;
        color: #303133;

        &.highlight {
          color: #409eff;
        }

        &.warning {
          color: #e6a23c;
        }

        &.success {
          color: #67c23a;
        }

        &.danger {
          color: #f56c6c;
        }
      }
    }
  }
}
</style>
