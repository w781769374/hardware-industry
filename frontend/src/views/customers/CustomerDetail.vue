<template>
  <div class="customer-detail">
    <!-- 页面标题 -->
    <div class="page-header">
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>返回
      </el-button>
      <h2>客户详情</h2>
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
          <el-descriptions-item label="客户名称">
            <span class="field-strong">{{ customer.name }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="客户编码">
            <span class="code-link">{{ customer.code || '-' }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="联系人">{{ customer.contact || '-' }}</el-descriptions-item>
          <el-descriptions-item label="联系电话">
            <span class="code-link">{{ customer.phone || '-' }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="邮箱">{{ customer.email || '-' }}</el-descriptions-item>
          <el-descriptions-item label="税号">{{ customer.tax_id || '-' }}</el-descriptions-item>
          <el-descriptions-item label="地址" :span="3">{{ customer.address || '-' }}</el-descriptions-item>
          <el-descriptions-item label="银行信息" :span="3">{{ customer.bank_info || '-' }}</el-descriptions-item>
          <el-descriptions-item label="备注" :span="3">{{ customer.remarks || '-' }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 统计信息 -->
      <el-row :gutter="20" class="stats-row">
        <el-col :xs="24" :sm="12" :lg="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">{{ stats.orderCount }}</div>
              <div class="stat-label">历史订单</div>
            </div>
          </el-card>
        </el-col>
        <el-col :xs="24" :sm="12" :lg="6">
          <el-card shadow="hover">
            <div class="stat-item">
            <div class="stat-value amount">¥{{ stats.totalAmount }}</div>
              <div class="stat-label">累计金额</div>
            </div>
          </el-card>
        </el-col>
        <el-col :xs="24" :sm="12" :lg="6">
          <el-card shadow="hover">
            <div class="stat-item">
            <div class="stat-value amount amount-warning">¥{{ stats.pendingAmount }}</div>
              <div class="stat-label">待结金额</div>
            </div>
          </el-card>
        </el-col>
        <el-col :xs="24" :sm="12" :lg="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">{{ stats.lastOrderDate || '-' }}</div>
              <div class="stat-label">最近订单</div>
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
import type { Customer } from '@/types'
import { getCustomer } from '@/api/customers'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const customer = ref<Customer>({} as Customer)

const stats = reactive({
  orderCount: 0,
  totalAmount: '0.00',
  pendingAmount: '0.00',
  lastOrderDate: ''
})

const fetchCustomerDetail = async () => {
  const id = route.params.id as string
  if (!id) return

  loading.value = true
  try {
    const res = await getCustomer(parseInt(id))
    customer.value = res
    // 模拟统计数据
    stats.orderCount = Math.floor(Math.random() * 50)
    stats.totalAmount = (Math.random() * 100000).toFixed(2)
    stats.pendingAmount = (Math.random() * 10000).toFixed(2)
    stats.lastOrderDate = new Date(Date.now() - Math.random() * 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]
  } catch (error) {
    console.error('Failed to fetch customer detail:', error)
    ElMessage.error('获取客户详情失败')
  } finally {
    loading.value = false
  }
}

const handleEdit = () => {
  router.push(`/customers/${route.params.id}/edit`)
}

const goBack = () => {
  router.push('/customers')
}

onMounted(() => {
  fetchCustomerDetail()
})
</script>

<style scoped lang="scss">
.customer-detail {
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
