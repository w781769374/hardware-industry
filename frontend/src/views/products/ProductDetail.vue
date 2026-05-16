<template>
  <div class="product-detail">
    <!-- 页面标题 -->
    <div class="page-header">
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>返回
      </el-button>
      <h2>产品详情</h2>
      <el-button type="primary" @click="handleEdit">
        <el-icon><Edit /></el-icon>编辑
      </el-button>
    </div>

    <!-- 加载中 -->
    <el-skeleton :rows="10" animated v-if="loading" />

    <!-- 内容 -->
    <template v-else>
      <!-- 基本信息 -->
      <el-card class="detail-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span>基本信息</span>
          </div>
        </template>
        <el-descriptions :column="3" border>
          <el-descriptions-item label="产品名称">{{ product.name }}</el-descriptions-item>
          <el-descriptions-item label="产品编码">{{ product.code || '-' }}</el-descriptions-item>
          <el-descriptions-item label="分类">{{ product.category || '-' }}</el-descriptions-item>
          <el-descriptions-item label="规格">{{ product.specification || '-' }}</el-descriptions-item>
          <el-descriptions-item label="单位">{{ product.unit }}</el-descriptions-item>
          <el-descriptions-item label="单价">¥{{ product.unit_price }}</el-descriptions-item>
          <el-descriptions-item label="成本价">¥{{ product.cost_price || '-' }}</el-descriptions-item>
          <el-descriptions-item label="备注" :span="3">{{ product.remarks || '-' }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 库存信息 -->
      <el-card class="detail-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span>库存信息</span>
          </div>
        </template>
        <el-row :gutter="20">
          <el-col :span="6">
            <div class="inventory-stat">
              <div class="label">当前库存</div>
              <div class="value" :class="{ warning: inventory.quantity < inventory.min_quantity }">{{ inventory.quantity }}</div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="inventory-stat">
              <div class="label">最低库存</div>
              <div class="value">{{ inventory.min_quantity }}</div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="inventory-stat">
              <div class="label">最高库存</div>
              <div class="value">{{ inventory.max_quantity || '-' }}</div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="inventory-stat">
              <div class="label">存放位置</div>
              <div class="value">{{ inventory.location || '-' }}</div>
            </div>
          </el-col>
        </el-row>
      </el-card>

      <!-- 统计信息 -->
      <el-row :gutter="20" class="stats-row">
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">{{ stats.saleCount }}</div>
              <div class="stat-label">销售次数</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">{{ stats.totalQuantity }}</div>
              <div class="stat-label">累计销量</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">¥{{ stats.totalAmount }}</div>
              <div class="stat-label">累计金额</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">{{ stats.lastSaleDate || '-' }}</div>
              <div class="stat-label">最近销售</div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Edit } from '@element-plus/icons-vue'
import type { Product } from '@/types'
import { getProduct } from '@/api/products'
import { getInventoryItem } from '@/api/inventory'

const route = useRoute()
const router = useRouter()

interface ProductInventoryView {
  quantity: number
  min_quantity: number
  max_quantity?: number | null
  location?: string
}

const loading = ref(false)
const product = ref<Product>({} as Product)
const inventory = ref<ProductInventoryView>({
  quantity: 0,
  min_quantity: 0,
  max_quantity: null,
  location: ''
})

const stats = reactive({
  saleCount: 0,
  totalQuantity: 0,
  totalAmount: '0.00',
  lastSaleDate: ''
})

const fetchProductDetail = async () => {
  const id = route.params.id as string
  if (!id) return

  loading.value = true
  try {
    const res = await getProduct(parseInt(id))
    product.value = res

    // 尝试获取库存信息
    try {
      const invRes = await getInventoryItem(parseInt(id))
      inventory.value = invRes
    } catch {
      // 库存可能不存在
      inventory.value = {
        quantity: 0,
        min_quantity: 10,
        max_quantity: null,
        location: ''
      }
    }

    // 模拟统计数据
    stats.saleCount = Math.floor(Math.random() * 100)
    stats.totalQuantity = Math.floor(Math.random() * 500)
    stats.totalAmount = (Math.random() * 50000).toFixed(2)
    stats.lastSaleDate = new Date(Date.now() - Math.random() * 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]
  } catch (error) {
    console.error('Failed to fetch product detail:', error)
    ElMessage.error('获取产品详情失败')
  } finally {
    loading.value = false
  }
}

const handleEdit = () => {
  router.push(`/products/${route.params.id}/edit`)
}

const goBack = () => {
  router.push('/products')
}

onMounted(() => {
  fetchProductDetail()
})
</script>

<style scoped lang="scss">
.product-detail {
  .page-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 20px;


    h2 {
      margin: 0;
      font-size: 20px;
      font-weight: 600;
    }
  }


  .detail-card {
    margin-bottom: 20px;
  }


  .inventory-stat {
    text-align: center;
    padding: 20px;


    .label {
      font-size: 14px;
      color: #606266;
      margin-bottom: 10px;
    }


    .value {
      font-size: 28px;
      font-weight: bold;
      color: #67c23a;


      &.warning {
        color: #f56c6c;
      }
    }
  }


  .stats-row {
    margin-top: 20px;


    .stat-item {
      text-align: center;
      padding: 10px;


      .stat-value {
        font-size: 24px;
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
}
</style>
