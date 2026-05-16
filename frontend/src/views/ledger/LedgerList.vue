<template>
  <div class="ledger-list">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>往来账管理</h2>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value">{{ stats.totalCustomers }}</div>
            <div class="stat-label">客户总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value amount-danger">¥{{ formatMoney(stats.totalReceivable) }}</div>
            <div class="stat-label">总应收款</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value amount-success">¥{{ formatMoney(stats.totalReceived) }}</div>
            <div class="stat-label">总已收款</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value amount-warning">¥{{ formatMoney(stats.totalOutstanding) }}</div>
            <div class="stat-label">总欠款</div>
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
            placeholder="客户名称"
            clearable
            @keyup.enter="handleSearch"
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
        :data="ledgerList"
        stripe
        v-loading="loading"
        @row-click="handleRowClick"
      >
        <el-table-column type="index" width="50" />
        <el-table-column prop="customer_name" label="客户名称" min-width="150">
          <template #default="{ row }">
            <span class="field-strong">{{ row.customer_name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="contact_person" label="联系人" width="120" />
        <el-table-column prop="phone" label="联系电话" width="130" />
        <el-table-column prop="total_receivable" label="应收金额" width="120" align="right">
          <template #default="{ row }">
            <span class="amount">¥{{ formatMoney(row.total_receivable) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="total_received" label="已收金额" width="120" align="right">
          <template #default="{ row }">
            <span class="amount amount-success">¥{{ formatMoney(row.total_received) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="total_outstanding" label="欠款金额" width="120" align="right">
          <template #default="{ row }">
            <span class="amount" :class="{ 'amount-danger': row.total_outstanding > 0 }">
              ¥{{ formatMoney(row.total_outstanding) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click.stop="handleView(row)">
              查看明细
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
import { ElMessage } from 'element-plus'
import { Search, RefreshRight } from '@element-plus/icons-vue'

interface LedgerSummary {
  customer_name: string
  contact_person: string
  phone: string
  total_receivable: number
  total_received: number
  total_outstanding: number
}

// 统计数据
const stats = reactive({
  totalCustomers: 0,
  totalReceivable: 0,
  totalReceived: 0,
  totalOutstanding: 0
})

// 搜索表单
const searchForm = reactive({
  keyword: ''
})

// 分页
const pagination = reactive({
  page: 1,
  size: 10,
  total: 0
})

// 列表数据
const ledgerList = ref<LedgerSummary[]>([])
const loading = ref(false)

// 格式化金额
const formatMoney = (amount?: number) => {
  if (amount === undefined || amount === null) return '0.00'
  return amount.toFixed(2)
}

// 获取列表数据
const fetchLedgerList = async () => {
  loading.value = true
  try {
    // TODO: 调用API获取往来账数据
    // const res = await getLedgerSummary({
    //   page: pagination.page,
    //   size: pagination.size,
    //   keyword: searchForm.keyword
    // })
    // ledgerList.value = res.items || []
    // pagination.total = res.total || 0

    // 模拟数据
    ledgerList.value = [
      {
        customer_name: '示例客户A',
        contact_person: '张先生',
        phone: '13800138000',
        total_receivable: 50000.00,
        total_received: 30000.00,
        total_outstanding: 20000.00
      },
      {
        customer_name: '示例客户B',
        contact_person: '李女士',
        phone: '13900139000',
        total_receivable: 30000.00,
        total_received: 30000.00,
        total_outstanding: 0.00
      }
    ]
    pagination.total = 2

    // 更新统计数据
    stats.totalCustomers = 2
    stats.totalReceivable = 80000.00
    stats.totalReceived = 60000.00
    stats.totalOutstanding = 20000.00
  } catch (error: any) {
    ElMessage.error('获取往来账列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchLedgerList()
}

// 重置搜索
const handleReset = () => {
  searchForm.keyword = ''
  pagination.page = 1
  fetchLedgerList()
}

// 分页大小变化
const handleSizeChange = (val: number) => {
  pagination.size = val
  fetchLedgerList()
}

// 分页页码变化
const handleCurrentChange = (val: number) => {
  pagination.page = val
  fetchLedgerList()
}

// 行点击
const handleRowClick = (_row: LedgerSummary) => {
  // TODO: 跳转到客户明细页
  // router.push(`/ledger/${row.customer_id}`)
}

// 查看明细
const handleView = (_row: LedgerSummary) => {
  // TODO: 跳转到客户明细页
  ElMessage.info('查看明细功能开发中')
}

onMounted(() => {
  fetchLedgerList()
})
</script>

<style scoped lang="scss">
.ledger-list {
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
