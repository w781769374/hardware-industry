<template>
  <div class="statement-list">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>对账单管理</h2>
      <el-button type="primary" @click="handleAdd">
        <el-icon><Plus /></el-icon>新建对账单
      </el-button>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value">{{ stats.draftCount }}</div>
            <div class="stat-label">草稿</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value">{{ stats.confirmedCount }}</div>
            <div class="stat-label">待发送</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value">{{ stats.sentCount }}</div>
            <div class="stat-label">待结算</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value" style="color: #67c23a;">¥{{ stats.unsettledAmount }}</div>
            <div class="stat-label">未结金额</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 搜索栏 -->
    <el-card class="search-card" shadow="never">
      <el-form :model="searchForm" inline>
        <el-form-item label="关键词">
          <el-input
            v-model="searchForm.keyword"
            placeholder="对账单号/客户名称"
            clearable
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="选择状态" clearable>
            <el-option label="草稿" value="draft" />
            <el-option label="已确认" value="confirmed" />
            <el-option label="已发送" value="sent" />
            <el-option label="已结算" value="settled" />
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

    <!-- 数据表格 -->
    <el-card class="table-card" shadow="never">
      <el-table
        class="interactive-table"
        :data="statementList"
        stripe
        v-loading="loading"
        @row-click="handleRowClick"
      >
        <el-table-column type="index" width="50" />
        <el-table-column prop="statement_no" label="对账单号" width="140">
          <template #default="{ row }">
            <span class="code-link">{{ row.statement_no }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="customer.name" label="客户" min-width="120">
          <template #default="{ row }">
            <span class="field-strong">{{ row.customer?.name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="statement_date" label="对账日期" width="100" />
        <el-table-column prop="start_date" label="开始日期" width="100" />
        <el-table-column prop="end_date" label="结束日期" width="100" />
        <el-table-column prop="total_amount" label="金额" width="100" align="right">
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
        <el-table-column label="操作" width="250" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click.stop="handleView(row)">
              查看
            </el-button>
            <el-button
              v-if="row.status === 'draft'"
              type="success"
              link
              size="small"
              @click.stop="handleConfirm(row)"
            >
              确认
            </el-button>
            <el-button
              v-if="row.status === 'confirmed'"
              type="warning"
              link
              size="small"
              @click.stop="handleSend(row)"
            >
              发送
            </el-button>
            <el-button
              v-if="row.status === 'sent'"
              type="success"
              link
              size="small"
              @click.stop="handleSettle(row)"
            >
              结算
            </el-button>
            <el-button
              v-if="['draft', 'confirmed'].includes(row.status)"
              type="danger"
              link
              size="small"
              @click.stop="handleDelete(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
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
import type { Statement } from '@/types'
import { getStatements, confirmStatement, sendStatement, settleStatement, deleteStatement } from '@/api/statements'

const router = useRouter()

// 统计数据
const stats = reactive({
  draftCount: 0,
  confirmedCount: 0,
  sentCount: 0,
  unsettledAmount: '0'
})

// 搜索表单
const searchForm = reactive({
  keyword: '',
  status: '',
  dateRange: [] as string[]
})

// 分页
const pagination = reactive({
  page: 1,
  size: 10,
  total: 0
})

// 列表数据
const statementList = ref<Statement[]>([])
const loading = ref(false)

// 获取状态类型
const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    draft: 'info',
    confirmed: 'warning',
    sent: 'primary',
    settled: 'success'
  }
  return map[status] || 'info'
}

// 获取状态标签
const getStatusLabel = (status: string) => {
  const map: Record<string, string> = {
    draft: '草稿',
    confirmed: '已确认',
    sent: '已发送',
    settled: '已结算'
  }
  return map[status] || status
}

// 获取统计数据
const fetchStats = async () => {
  try {
    const [draftRes, confirmedRes, sentRes] = await Promise.all([
      getStatements({ status: 'draft', size: 1 }),
      getStatements({ status: 'confirmed', size: 1 }),
      getStatements({ status: 'sent', size: 1 })
    ])

    stats.draftCount = draftRes.total
    stats.confirmedCount = confirmedRes.total
    stats.sentCount = sentRes.total
  } catch (error) {
    console.error('Failed to fetch stats:', error)
  }
}

// 获取对账单列表
const fetchStatementList = async () => {
  loading.value = true
  try {
    const params: any = {
      page: pagination.page,
      size: pagination.size,
      keyword: searchForm.keyword || undefined,
      status: searchForm.status || undefined
    }

    if (searchForm.dateRange && searchForm.dateRange.length === 2) {
      params.start_date = searchForm.dateRange[0]
      params.end_date = searchForm.dateRange[1]
    }

    const res = await getStatements(params)
    statementList.value = res.items
    pagination.total = res.total
  } catch (error) {
    console.error('Failed to fetch statements:', error)
    ElMessage.error('获取对账单列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchStatementList()
}

// 重置搜索
const handleReset = () => {
  searchForm.keyword = ''
  searchForm.status = ''
  searchForm.dateRange = []
  pagination.page = 1
  fetchStatementList()
}

// 分页大小变化
const handleSizeChange = (val: number) => {
  pagination.size = val
  fetchStatementList()
}

// 分页页码变化
const handleCurrentChange = (val: number) => {
  pagination.page = val
  fetchStatementList()
}

// 新建对账单
const handleAdd = () => {
  router.push('/statements/create')
}

// 查看对账单
const handleView = (row: Statement) => {
  router.push(`/statements/${row.id}`)
}

// 确认对账单
const handleConfirm = async (row: Statement) => {
  try {
    await ElMessageBox.confirm(
      `确定要确认对账单 "${row.statement_no}" 吗？`,
      '确认对账单',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await confirmStatement(row.id)
    ElMessage.success('确认成功')
    fetchStatementList()
    fetchStats()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to confirm statement:', error)
      ElMessage.error('确认失败')
    }
  }
}

// 发送对账单
const handleSend = async (row: Statement) => {
  try {
    await ElMessageBox.confirm(
      `确定要发送对账单 "${row.statement_no}" 给客户吗？`,
      '发送对账单',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await sendStatement(row.id)
    ElMessage.success('发送成功')
    fetchStatementList()
    fetchStats()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to send statement:', error)
      ElMessage.error('发送失败')
    }
  }
}

// 结算对账单
const handleSettle = async (row: Statement) => {
  try {
    await ElMessageBox.confirm(
      `确定要结算对账单 "${row.statement_no}" 吗？结算后单据将完成。`,
      '结算对账单',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await settleStatement(row.id)
    ElMessage.success('结算成功')
    fetchStatementList()
    fetchStats()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to settle statement:', error)
      ElMessage.error('结算失败')
    }
  }
}

// 删除对账单
const handleDelete = async (row: Statement) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除对账单 "${row.statement_no}" 吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await deleteStatement(row.id)
    ElMessage.success('删除成功')
    fetchStatementList()
    fetchStats()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to delete statement:', error)
      ElMessage.error('删除失败')
    }
  }
}

// 行点击
const handleRowClick = (row: Statement) => {
  router.push(`/statements/${row.id}`)
}

onMounted(() => {
  fetchStats()
  fetchStatementList()
})
</script>

<style scoped lang="scss">
.statement-list {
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

  .stats-row {
    margin-bottom: 20px;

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
  }

  .search-card {
    margin-bottom: 20px;
  }

  .table-card {
    .pagination-container {
      display: flex;
      justify-content: flex-end;
      margin-top: 20px;
    }
  }
}
</style>
