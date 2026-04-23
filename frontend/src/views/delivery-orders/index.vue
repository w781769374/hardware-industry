<template>
  <div class="delivery-orders-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>送货单管理</span>
          <el-button type="primary" @click="handleAdd">
            <el-icon><Plus /></el-icon>
            新增送货单
          </el-button>
        </div>
      </template>

      <!-- 搜索栏 -->
      <el-form :model="searchForm" inline class="search-form">
        <el-form-item label="单号">
          <el-input v-model="searchForm.order_no" placeholder="请输入单号" clearable />
        </el-form-item>
        <el-form-item label="客户">
          <el-input v-model="searchForm.customer_name" placeholder="请输入客户名称" clearable />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="请选择状态" clearable style="width: 120px;">
            <el-option label="待处理" value="pending" />
            <el-option label="处理中" value="processing" />
            <el-option label="已送达" value="delivered" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon>
            重置
          </el-button>
        </el-form-item>
      </el-form>

      <!-- 数据表格 -->
      <el-table
        v-loading="loading"
        :data="tableData"
        border
        stripe
        style="width: 100%"
      >
        <el-table-column type="index" label="#" width="50" />
        <el-table-column prop="order_no" label="送货单号" width="160" />
        <el-table-column prop="customer" label="客户" min-width="150">
          <template #default="{ row }">
            {{ row.customer?.name || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="order_date" label="订单日期" width="120">
          <template #default="{ row }">
            {{ formatDate(row.order_date) }}
          </template>
        </el-table-column>
        <el-table-column prop="delivery_date" label="送货日期" width="120">
          <template #default="{ row }">
            {{ row.delivery_date ? formatDate(row.delivery_date) : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="total_amount" label="总金额" width="120" align="right">
          <template #default="{ row }">
            ¥{{ row.total_amount?.toFixed(2) || '0.00' }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleView(row)">
              查看
            </el-button>
            <el-button v-if="row.status === 'pending'" link type="primary" size="small" @click="handleEdit(row)">
              编辑
            </el-button>
            <el-button v-if="row.status === 'pending'" link type="danger" size="small" @click="handleDelete(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.page_size"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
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
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search, Refresh } from '@element-plus/icons-vue'
import type { DeliveryOrder } from '@/types'

// 搜索表单
const searchForm = reactive({
  order_no: '',
  customer_name: '',
  status: ''
})

// 分页
const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

// 表格数据
const loading = ref(false)
const tableData = ref<DeliveryOrder[]>([])

// 状态映射
const statusMap: Record<string, { label: string; type: 'success' | 'warning' | 'info' | 'danger' | 'primary' }> = {
  pending: { label: '待处理', type: 'warning' },
  processing: { label: '处理中', type: 'primary' },
  delivered: { label: '已送达', type: 'success' },
  cancelled: { label: '已取消', type: 'info' }
}

const getStatusLabel = (status: string) => {
  return statusMap[status]?.label || status
}

const getStatusType = (status: string) => {
  return statusMap[status]?.type || 'info'
}

// 日期格式化
const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleDateString('zh-CN')
}

// 获取列表数据
const fetchData = async () => {
  loading.value = true
  try {
    // 模拟API调用
    await new Promise(resolve => setTimeout(resolve, 500))

    // 模拟数据
    const mockData: DeliveryOrder[] = [
      {
        id: 1,
        order_no: 'DO20240101001',
        customer_id: 1,
        customer: { id: 1, name: '张三五金店', code: 'CUST001', is_active: true, created_at: '', updated_at: '' },
        order_date: '2024-01-01',
        delivery_date: '2024-01-02',
        status: 'delivered',
        total_amount: 5000.00,
        created_at: '2024-01-01T00:00:00',
        updated_at: '2024-01-01T00:00:00'
      },
      {
        id: 2,
        order_no: 'DO20240101002',
        customer_id: 2,
        customer: { id: 2, name: '李四建材行', code: 'CUST002', is_active: true, created_at: '', updated_at: '' },
        order_date: '2024-01-01',
        status: 'pending',
        total_amount: 8000.00,
        created_at: '2024-01-01T00:00:00',
        updated_at: '2024-01-01T00:00:00'
      }
    ]

    tableData.value = mockData
    pagination.total = 100
  } catch (error) {
    ElMessage.error('获取数据失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchData()
}

// 重置
const handleReset = () => {
  searchForm.order_no = ''
  searchForm.customer_name = ''
  searchForm.status = ''
  pagination.page = 1
  fetchData()
}

// 分页
const handleSizeChange = (val: number) => {
  pagination.page_size = val
  fetchData()
}

const handleCurrentChange = (val: number) => {
  pagination.page = val
  fetchData()
}

// 新增
const handleAdd = () => {
  ElMessage.info('新增送货单功能开发中')
}

// 查看
const handleView = (row: DeliveryOrder) => {
  ElMessage.info(`查看送货单: ${row.order_no}`)
}

// 编辑
const handleEdit = (row: DeliveryOrder) => {
  ElMessage.info(`编辑送货单: ${row.order_no}`)
}

// 删除
const handleDelete = (row: DeliveryOrder) => {
  ElMessageBox.confirm(
    `确定要删除送货单 "${row.order_no}" 吗？`,
    '确认删除',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(() => {
    ElMessage.success('删除成功')
    fetchData()
  }).catch(() => {})
}

onMounted(() => {
  fetchData()
})
</script>

<style scoped lang="scss">
.delivery-orders-page {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .search-form {
    margin-bottom: 20px;
  }

  .pagination-wrapper {
    display: flex;
    justify-content: flex-end;
    margin-top: 20px;
  }
}
</style>
