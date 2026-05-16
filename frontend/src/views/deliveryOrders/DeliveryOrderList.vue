<template>
  <div class="delivery-order-list">
    <div class="page-header">
      <h2>送货单管理</h2>
      <el-button type="primary" @click="handleAdd">
        <el-icon><Plus /></el-icon>新建送货单
      </el-button>
    </div>

    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value">{{ stats.draftCount }}</div>
            <div class="stat-label">未送出</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value">{{ stats.deliveredCount }}</div>
            <div class="stat-label">待确认</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value">{{ stats.confirmedCount }}</div>
            <div class="stat-label">已确认</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value">{{ stats.cancelledCount }}</div>
            <div class="stat-label">已取消</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="search-card" shadow="never">
      <el-form :model="searchForm" inline>
        <el-form-item label="关键字">
          <el-input v-model="searchForm.keyword" placeholder="单号/客户名称" clearable @keyup.enter="handleSearch" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="选择状态" clearable>
            <el-option label="未送出" value="draft" />
            <el-option label="待确认" value="delivered" />
            <el-option label="已确认" value="confirmed" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
        </el-form-item>
        <el-form-item label="日期范围">
          <el-date-picker
            v-model="searchForm.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>搜索
          </el-button>
          <el-button @click="handleReset">
            <el-icon><RefreshRight /></el-icon>重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card class="table-card" shadow="never">
      <el-table class="interactive-table" :data="orderList" stripe v-loading="loading" @row-click="handleView">
        <el-table-column type="index" width="50" />
        <el-table-column prop="order_no" label="送货单号" width="150">
          <template #default="{ row }">
            <el-link type="primary" :underline="false" @click.stop="handleView(row)">
              <span class="code-link">{{ row.order_no }}</span>
            </el-link>
          </template>
        </el-table-column>
        <el-table-column prop="customer.name" label="客户" min-width="130">
          <template #default="{ row }">
            <span class="field-strong">{{ row.customer?.name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="order_date" label="下单日期" width="110" />
        <el-table-column prop="delivery_date" label="送货日期" width="110" />
        <el-table-column prop="total_amount" label="金额" width="110" align="right">
          <template #default="{ row }">
            <span class="amount">¥{{ row.total_amount }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small" effect="light">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="260" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click.stop="handleView(row)">查看</el-button>
            <el-button v-if="row.status === 'draft'" type="primary" link size="small" @click.stop="handleEdit(row)">编辑</el-button>
            <el-button v-if="row.status === 'draft'" type="warning" link size="small" @click.stop="handleSend(row)">送出</el-button>
            <el-button v-if="canExport(row)" type="success" link size="small" @click.stop="handleExport(row)">导出明细</el-button>
            <el-button v-if="row.status === 'delivered'" type="warning" link size="small" @click.stop="handleFinalConfirm(row)">核对确认</el-button>
            <el-button v-if="row.status === 'draft' || row.status === 'delivered'" type="danger" link size="small" @click.stop="handleCancel(row)">取消</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-container">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :page-sizes="[10, 20, 50, 100]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search, RefreshRight } from '@element-plus/icons-vue'
import type { DeliveryOrder } from '@/types'
import { getDeliveryOrders, sendDeliveryOrder, cancelDeliveryOrder, exportDeliveryOrderExcel } from '@/api/deliveryOrders'

const router = useRouter()

const stats = reactive({
  draftCount: 0,
  deliveredCount: 0,
  confirmedCount: 0,
  cancelledCount: 0
})

const searchForm = reactive({
  keyword: '',
  status: '',
  dateRange: [] as string[]
})

const pagination = reactive({
  page: 1,
  size: 10,
  total: 0
})

const orderList = ref<DeliveryOrder[]>([])
const loading = ref(false)

const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    draft: 'info',
    delivered: 'warning',
    confirmed: 'success',
    cancelled: 'danger'
  }
  return map[status] || 'info'
}

const getStatusLabel = (status: string) => {
  const map: Record<string, string> = {
    draft: '未送出',
    delivered: '待确认',
    confirmed: '已确认',
    cancelled: '已取消'
  }
  return map[status] || status
}

const fetchStats = async () => {
  try {
    const [draftRes, deliveredRes, confirmedRes, cancelledRes] = await Promise.all([
      getDeliveryOrders({ status: 'draft', size: 1 }),
      getDeliveryOrders({ status: 'delivered', size: 1 }),
      getDeliveryOrders({ status: 'confirmed', size: 1 }),
      getDeliveryOrders({ status: 'cancelled', size: 1 })
    ])
    stats.draftCount = draftRes.total
    stats.deliveredCount = deliveredRes.total
    stats.confirmedCount = confirmedRes.total
    stats.cancelledCount = cancelledRes.total
  } catch (error) {
    console.error('Failed to fetch stats:', error)
  }
}

const fetchOrderList = async () => {
  loading.value = true
  try {
    const params: any = {
      page: pagination.page,
      size: pagination.size,
      keyword: searchForm.keyword || undefined,
      status: searchForm.status || undefined
    }
    if (searchForm.dateRange?.length === 2) {
      params.start_date = searchForm.dateRange[0]
      params.end_date = searchForm.dateRange[1]
    }
    const res = await getDeliveryOrders(params)
    orderList.value = res.items
    pagination.total = res.total
  } catch (error) {
    console.error('Failed to fetch delivery orders:', error)
    ElMessage.error('获取送货单列表失败')
  } finally {
    loading.value = false
  }
}

const refresh = () => {
  fetchOrderList()
  fetchStats()
}

const handleSearch = () => {
  pagination.page = 1
  fetchOrderList()
}

const handleReset = () => {
  searchForm.keyword = ''
  searchForm.status = ''
  searchForm.dateRange = []
  pagination.page = 1
  fetchOrderList()
}

const handleSizeChange = (val: number) => {
  pagination.size = val
  fetchOrderList()
}

const handleCurrentChange = (val: number) => {
  pagination.page = val
  fetchOrderList()
}

const handleAdd = () => {
  router.push('/delivery-orders/create')
}

const handleView = (row: DeliveryOrder) => {
  router.push(`/delivery-orders/${row.id}`)
}

const handleEdit = (row: DeliveryOrder) => {
  router.push(`/delivery-orders/${row.id}/edit`)
}

const handleFinalConfirm = (row: DeliveryOrder) => {
  router.push(`/delivery-orders/${row.id}/edit?confirm=1`)
}

const canExport = (row: DeliveryOrder) => ['delivered', 'confirmed', 'reconciled'].includes(row.status)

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

const handleExport = async (row: DeliveryOrder) => {
  try {
    const blob = await exportDeliveryOrderExcel(row.id)
    downloadBlob(blob, `送货单_${row.order_no}.xlsx`)
    ElMessage.success('导出成功')
  } catch (error) {
    console.error('Failed to export delivery order:', error)
    ElMessage.error('导出失败')
  }
}

const handleSend = async (row: DeliveryOrder) => {
  try {
    await ElMessageBox.confirm(`确定要送出送货单"${row.order_no}"吗？`, '送出单据', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await sendDeliveryOrder(row.id)
    ElMessage.success('已送出，等待最终确认')
    refresh()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to send delivery order:', error)
      ElMessage.error('送出失败')
    }
  }
}

const handleCancel = async (row: DeliveryOrder) => {
  try {
    await ElMessageBox.confirm(`确定要取消送货单"${row.order_no}"吗？`, '确认取消', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await cancelDeliveryOrder(row.id)
    ElMessage.success('取消成功')
    refresh()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to cancel delivery order:', error)
      ElMessage.error('取消失败')
    }
  }
}

onMounted(refresh)
</script>

<style scoped lang="scss">
.delivery-order-list {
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
  }

  .stats-row,
  .search-card {
    margin-bottom: 20px;
  }

  .stat-item {
    text-align: center;
    padding: 10px;

    .stat-value {
      font-size: 28px;
      font-weight: bold;
      color: #409eff;
      margin-bottom: 5px;
    }

    .stat-label {
      font-size: 14px;
      color: #606266;
    }
  }

  .pagination-container {
    display: flex;
    justify-content: flex-end;
    margin-top: 20px;
  }
}
</style>
