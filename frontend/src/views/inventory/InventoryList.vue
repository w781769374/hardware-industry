<template>
  <div class="inventory-list">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>库存管理</h2>
      <el-button type="primary" @click="handleAdd">
        <el-icon><Plus /></el-icon>入库操作
      </el-button>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value">{{ stats.totalProducts }}</div>
            <div class="stat-label">库存品种</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value" style="color: #f56c6c;">{{ stats.lowStockCount }}</div>
            <div class="stat-label">低库存预警</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value">{{ stats.totalValue }}</div>
            <div class="stat-label">库存总值</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-value">{{ stats.zeroStockCount }}</div>
            <div class="stat-label">缺货产品</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 搜索栏 -->
    <el-card class="search-card" shadow="never">
      <el-form :model="searchForm" inline>
        <el-form-item label="产品">
          <el-input
            v-model="searchForm.keyword"
            placeholder="产品名称/编码"
            clearable
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item label="库存状态">
          <el-select v-model="searchForm.status" placeholder="选择状态" clearable>
            <el-option label="正常" value="normal" />
            <el-option label="低库存" value="low" />
            <el-option label="缺货" value="out" />
          </el-select>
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
        :data="inventoryList"
        stripe
        v-loading="loading"
        @row-click="handleRowClick"
      >
        <el-table-column type="index" width="50" />
        <el-table-column prop="product.code" label="产品编码" width="120">
          <template #default="{ row }">
            <span class="code-link">{{ row.product?.code || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="product.name" label="产品名称" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="field-strong">{{ row.product?.name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="product.category" label="分类" width="100" />
        <el-table-column prop="product.specification" label="规格" width="120" />
        <el-table-column prop="quantity" label="当前库存" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getStockStatus(row).type" effect="light">
              {{ row.quantity }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="min_quantity" label="最低库存" width="100" align="center" />
        <el-table-column prop="location" label="存放位置" width="120" />
        <el-table-column label="库存状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getStockStatus(row).type" size="small" effect="light">
              {{ getStockStatus(row).label }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click.stop="handleEdit(row)">
              调整库存
            </el-button>
            <el-button type="success" link size="small" @click.stop="handleInbound(row)">
              入库
            </el-button>
            <el-button type="warning" link size="small" @click.stop="handleOutbound(row)">
              出库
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

    <!-- 库存调整对话框 -->
    <el-dialog
      v-model="adjustDialogVisible"
      title="库存调整"
      width="500px"
      destroy-on-close
    >
      <el-form :model="adjustForm" label-width="100px">
        <el-form-item label="产品">
          <span>{{ currentProduct?.product?.name }}</span>
        </el-form-item>
        <el-form-item label="当前库存">
          <span>{{ currentProduct?.quantity }}</span>
        </el-form-item>
        <el-form-item label="新库存数量" prop="quantity">
          <el-input-number
            v-model="adjustForm.quantity"
            :min="0"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="最低库存" prop="min_quantity">
          <el-input-number
            v-model="adjustForm.min_quantity"
            :min="0"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="存放位置" prop="location">
          <el-input v-model="adjustForm.location" placeholder="请输入存放位置" />
        </el-form-item>
        <el-form-item label="调整原因" prop="reason">
          <el-input
            v-model="adjustForm.reason"
            type="textarea"
            :rows="2"
            placeholder="请输入调整原因"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="adjustDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleAdjustSubmit" :loading="adjusting">
          确定
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus, Search, RefreshRight } from '@element-plus/icons-vue'
import type { Inventory } from '@/types'
import { getInventory, updateInventory, getLowStock } from '@/api/inventory'

// 统计数据
const stats = reactive({
  totalProducts: 0,
  lowStockCount: 0,
  totalValue: '0',
  zeroStockCount: 0
})

// 搜索表单
const searchForm = reactive({
  keyword: '',
  status: ''
})

// 分页
const pagination = reactive({
  page: 1,
  size: 10,
  total: 0
})

// 列表数据
const inventoryList = ref<Inventory[]>([])
const loading = ref(false)

// 库存调整对话框
const adjustDialogVisible = ref(false)
const adjusting = ref(false)
const currentProduct = ref<Inventory | null>(null)
const adjustForm = reactive({
  quantity: 0,
  min_quantity: 0,
  location: '',
  reason: ''
})

// 获取库存状态
const getStockStatus = (row: Inventory) => {
  if (row.quantity === 0) {
    return { type: 'danger' as const, label: '缺货' }
  } else if (row.quantity < row.min_quantity) {
    return { type: 'warning' as const, label: '低库存' }
  } else {
    return { type: 'success' as const, label: '正常' }
  }
}

// 获取统计数据
const fetchStats = async () => {
  try {
    const res = await getInventory({ size: 1 })
    stats.totalProducts = res.total

    const lowStockRes = await getLowStock()
    stats.lowStockCount = lowStockRes.length

    // 计算缺货数量和总值（简化处理）
    stats.zeroStockCount = 0
    stats.totalValue = '0'
  } catch (error) {
    console.error('Failed to fetch stats:', error)
  }
}

// 获取库存列表
const fetchInventoryList = async () => {
  loading.value = true
  try {
    const res = await getInventory({
      page: pagination.page,
      size: pagination.size,
      keyword: searchForm.keyword || undefined
    })
    inventoryList.value = res.items
    pagination.total = res.total
  } catch (error) {
    console.error('Failed to fetch inventory:', error)
    ElMessage.error('获取库存列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchInventoryList()
}

// 重置搜索
const handleReset = () => {
  searchForm.keyword = ''
  searchForm.status = ''
  pagination.page = 1
  fetchInventoryList()
}

// 分页大小变化
const handleSizeChange = (val: number) => {
  pagination.size = val
  fetchInventoryList()
}

// 分页页码变化
const handleCurrentChange = (val: number) => {
  pagination.page = val
  fetchInventoryList()
}

// 新增入库
const handleAdd = () => {
  // TODO: 打开入库对话框
  ElMessage.info('入库功能开发中')
}

// 调整库存
const handleEdit = (row: Inventory) => {
  currentProduct.value = row
  adjustForm.quantity = row.quantity
  adjustForm.min_quantity = row.min_quantity
  adjustForm.location = row.location || ''
  adjustForm.reason = ''
  adjustDialogVisible.value = true
}

// 入库
const handleInbound = (_row: Inventory) => {
  // TODO: 入库操作
  ElMessage.info('入库功能开发中')
}

// 出库
const handleOutbound = (_row: Inventory) => {
  // TODO: 出库操作
  ElMessage.info('出库功能开发中')
}

// 提交库存调整
const handleAdjustSubmit = async () => {
  if (!currentProduct.value) return

  adjusting.value = true
  try {
    await updateInventory(currentProduct.value.id, {
      quantity: adjustForm.quantity,
      min_quantity: adjustForm.min_quantity,
      location: adjustForm.location
    })

    ElMessage.success('库存调整成功')
    adjustDialogVisible.value = false
    fetchInventoryList()
    fetchStats()
  } catch (error) {
    console.error('Failed to adjust inventory:', error)
    ElMessage.error('库存调整失败')
  } finally {
    adjusting.value = false
  }
}

// 行点击
const handleRowClick = (_row: Inventory) => {
  // TODO: 查看库存详情
  // router.push(`/inventory/${row.id}`)
}

onMounted(() => {
  fetchStats()
  fetchInventoryList()
})
</script>

<style scoped lang="scss">
.inventory-list {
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
