<template>
  <div class="supplier-detail">
    <!-- 页面标题 -->
    <div class="page-header">
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>返回
      </el-button>
      <h2>供应商详情</h2>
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
          <el-descriptions-item label="供应商名称">{{ supplier.name }}</el-descriptions-item>
          <el-descriptions-item label="供应商编码">{{ supplier.code || '-' }}</el-descriptions-item>
          <el-descriptions-item label="联系人">{{ supplier.contact || '-' }}</el-descriptions-item>
          <el-descriptions-item label="联系电话">{{ supplier.phone || '-' }}</el-descriptions-item>
          <el-descriptions-item label="邮箱">{{ supplier.email || '-' }}</el-descriptions-item>
          <el-descriptions-item label="税号">{{ supplier.tax_id || '-' }}</el-descriptions-item>
          <el-descriptions-item label="地址" :span="3">{{ supplier.address || '-' }}</el-descriptions-item>
          <el-descriptions-item label="银行信息" :span="3">{{ supplier.bank_info || '-' }}</el-descriptions-item>
          <el-descriptions-item label="备注" :span="3">{{ supplier.remarks || '-' }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 统计信息 -->
      <el-row :gutter="20" class="stats-row">
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">{{ stats.purchaseCount }}</div>
              <div class="stat-label">采购记录</div>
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
              <div class="stat-value">¥{{ stats.pendingAmount }}</div>
              <div class="stat-label">待付金额</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">{{ stats.lastPurchaseDate || '-' }}</div>
              <div class="stat-label">最近采购</div>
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
import type { Supplier } from '@/types'
import { getSupplier } from '@/api/suppliers'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const supplier = ref<Supplier>({} as Supplier)

const stats = reactive({
  purchaseCount: 0,
  totalAmount: '0.00',
  pendingAmount: '0.00',
  lastPurchaseDate: ''
})

const fetchSupplierDetail = async () => {
  const id = route.params.id as string
  if (!id) return

  loading.value = true
  try {
    const res = await getSupplier(parseInt(id))
    supplier.value = res
    // 模拟统计数据
    stats.purchaseCount = Math.floor(Math.random() * 30)
    stats.totalAmount = (Math.random() * 50000).toFixed(2)
    stats.pendingAmount = (Math.random() * 5000).toFixed(2)
    stats.lastPurchaseDate = new Date(Date.now() - Math.random() * 60 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]
  } catch (error) {
    console.error('Failed to fetch supplier detail:', error)
    ElMessage.error('获取供应商详情失败')
  } finally {
    loading.value = false
  }
}

const handleEdit = () => {
  router.push(`/suppliers/${route.params.id}/edit`)
}

const goBack = () => {
  router.push('/suppliers')
}

onMounted(() => {
  fetchSupplierDetail()
})
</script>

<style scoped lang="scss">
.supplier-detail {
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
