<template>
  <div class="inventory-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>库存管理</span>
          <el-button type="primary" @click="handleRefresh">
            <el-icon><Refresh /></el-icon>
            刷新库存
          </el-button>
        </div>
      </template>

      <!-- 搜索栏 -->
      <el-form :model="searchForm" inline class="search-form">
        <el-form-item label="产品名称">
          <el-input v-model="searchForm.product_name" placeholder="请输入产品名称" clearable />
        </el-form-item>
        <el-form-item label="存放位置">
          <el-input v-model="searchForm.location" placeholder="请输入存放位置" clearable />
        </el-form-item>
        <el-form-item label="库存状态">
          <el-select v-model="searchForm.stock_status" placeholder="请选择状态" clearable style="width: 140px;">
            <el-option label="库存充足" value="normal" />
            <el-option label="库存不足" value="low" />
            <el-option label="库存过剩" value="over" />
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
        <el-table-column prop="product" label="产品名称" min-width="180">
          <template #default="{ row }">
            <div class="product-info">
              <div class="product-name">{{ row.product?.name || '-' }}</div>
              <div class="product-spec">{{ row.product?.specification || '-' }}</div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="quantity" label="当前库存" width="120" align="right">
          <template #default="{ row }">
            <span :class="{ 'text-danger': row.is_low_stock, 'text-success': !row.is_low_stock }">
              {{ row.quantity }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="min_quantity" label="最小库存" width="120" align="right">
          <template #default="{ row }">
            {{ row.min_quantity || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="max_quantity" label="最大库存" width="120" align="right">
          <template #default="{ row }">
            {{ row.max_quantity || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="location" label="存放位置" min-width="150" />
        <el-table-column prop="last_updated" label="最后更新" width="160">
          <template #default="{ row }">
            {{ formatDateTime(row.last_updated) }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.is_low_stock" type="danger" size="small">库存不足</el-tag>
            <el-tag v-else-if="row.is_overstock" type="warning" size="small">库存过剩</el-tag>
            <el-tag v-else type="success" size="small">库存正常</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleAdjust(row)">
              调整库存
            </el-button>
            <el-button link type="primary" size="small" @click="handleHistory(row)">
              历史记录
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

// 搜索表单
const searchForm = reactive({
  product_name: '',
  location: '',
  stock_status: ''
})

// 分页
const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

// 表格数据
const loading = ref(false)
const tableData = ref<any[]>([])

// 日期时间格式化
const formatDateTime = (dateStr: string) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

// 获取列表数据
const fetchData = async () => {
  loading.value = true
  try {
    // 模拟API调用
    await new Promise(resolve => setTimeout(resolve, 500))

    // 模拟数据
    const mockData = [
      {
        id: 1,
        product: { id: 1, name: '螺丝刀套装', specification: '6件套', unit: '套' },
        quantity: 50,
        min_quantity: 10,
        max_quantity: 100,
        location: 'A区-01-02',
        is_low_stock: false,
        is_overstock: false,
        last_updated: '2024-01-15T10:30:00'
      },
      {
        id: 2,
        product: { id: 2, name: '电钻', specification: '12V锂电池', unit: '台' },
        quantity: 8,
        min_quantity: 10,
        max_quantity: 50,
        location: 'A区-02-01',
        is_low_stock: true,
        is_overstock: false,
        last_updated: '2024-01-14T15:20:00'
      },
      {
        id: 3,
        product: { id: 3, name: '水平尺', specification: '600mm', unit: '把' },
        quantity: 120,
        min_quantity: 20,
        max_quantity: 100,
        location: 'B区-01-03',
        is_low_stock: false,
        is_overstock: true,
        last_updated: '2024-01-13T09:15:00'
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
  searchForm.product_name = ''
  searchForm.location = ''
  searchForm.stock_status = ''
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

// 刷新
const handleRefresh = () => {
  fetchData()
}

// 调整库存
const handleAdjust = (row: any) => {
  ElMessage.info(`调整库存: ${row.product?.name}`)
}

// 历史记录
const handleHistory = (row: any) => {
  ElMessage.info(`查看历史记录: ${row.product?.name}`)
}

onMounted(() => {
  fetchData()
})
</script>

<style scoped lang="scss">
.inventory-page {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .search-form {
    margin-bottom: 20px;
  }

  .product-info {
    .product-name {
      font-weight: 500;
      color: #303133;
      margin-bottom: 4px;
    }

    .product-spec {
      font-size: 12px;
      color: #909399;
    }
  }

  .text-danger {
    color: #f56c6c;
    font-weight: 600;
  }

  .text-success {
    color: #67c23a;
  }

  .pagination-wrapper {
    display: flex;
    justify-content: flex-end;
    margin-top: 20px;
  }
}
</style>
