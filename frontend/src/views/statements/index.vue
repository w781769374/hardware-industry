<template>
  <div class="statements-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>对账管理</span>
          <el-button type="primary" @click="handleAdd">
            <el-icon><Plus /></el-icon>
            新增对账单
          </el-button>
        </div>
      </template>

      <!-- 搜索栏 -->
      <el-form :model="searchForm" inline class="search-form">
        <el-form-item label="对账单号">
          <el-input v-model="searchForm.statement_no" placeholder="请输入对账单号" clearable />
        </el-form-item>
        <el-form-item label="客户">
          <el-input v-model="searchForm.customer_name" placeholder="请输入客户名称" clearable />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="请选择状态" clearable style="width: 120px;">
            <el-option label="草稿" value="draft" />
            <el-option label="已确认" value="confirmed" />
            <el-option label="已发送" value="sent" />
            <el-option label="已结清" value="settled" />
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
        <el-table-column prop="statement_no" label="对账单号" width="160" />
        <el-table-column prop="customer" label="客户" min-width="150">
          <template #default="{ row }">
            {{ row.customer?.name || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="period_start" label="开始日期" width="120">
          <template #default="{ row }">
            {{ formatDate(row.period_start) }}
          </template>
        </el-table-column>
        <el-table-column prop="period_end" label="结束日期" width="120">
          <template #default="{ row }">
            {{ formatDate(row.period_end) }}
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
            <el-button v-if="row.status === 'draft'" link type="primary" size="small" @click="handleEdit(row)">
              编辑
            </el-button>
            <el-button v-if="row.status === 'draft'" link type="danger" size="small" @click="handleDelete(row)">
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
import type { Statement } from '@/types'

// 搜索表单
const searchForm = reactive({
  statement_no: '',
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
const tableData = ref<Statement[]>([])

// 状态映射
const statusMap: Record<string, { label: string; type: 'success' | 'warning' | 'info' | 'danger' | 'primary' }> = {
  draft: { label: '草稿', type: 'info' },
  confirmed: { label: '已确认', type: 'primary' },
  sent: { label: '已发送', type: 'warning' },
  settled: { label: '已结清', type: 'success' }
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
    const mockData: Statement[] = [
      {
        id: 1,
        statement_no: 'ST20240101001',
        customer_id: 1,
        customer: { id: 1, name: '张三五金店', code: 'CUST001', is_active: true, created_at: '', updated_at: '' },
        period_start: '2024-01-01',
        period_end: '2024-01-31',
        year: 2024,
        month: 1,
        opening_balance: 0,
        current_amount: 15000,
        total_receivable: 15000,
        received_amount: 0,
        closing_balance: 15000,
        total_amount: 15000,
        delivery_count: 5,
        status: 'confirmed',
        created_at: '2024-01-01T00:00:00',
        updated_at: '2024-01-01T00:00:00'
      },
      {
        id: 2,
        statement_no: 'ST20240101002',
        customer_id: 2,
        customer: { id: 2, name: '李四建材行', code: 'CUST002', is_active: true, created_at: '', updated_at: '' },
        period_start: '2024-01-01',
        period_end: '2024-01-31',
        year: 2024,
        month: 1,
        opening_balance: 5000,
        current_amount: 20000,
        total_receivable: 25000,
        received_amount: 20000,
        closing_balance: 5000,
        total_amount: 25000,
        delivery_count: 8,
        status: 'settled',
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
  searchForm.statement_no = ''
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
  ElMessage.info('新增对账单功能开发中')
}

// 查看
const handleView = (row: Statement) => {
  ElMessage.info(`查看对账单: ${row.statement_no}`)
}

// 编辑
const handleEdit = (row: Statement) => {
  ElMessage.info(`编辑对账单: ${row.statement_no}`)
}

// 删除
const handleDelete = (row: Statement) => {
  ElMessageBox.confirm(
    `确定要删除对账单 "${row.statement_no}" 吗？`,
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
.statements-page {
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
