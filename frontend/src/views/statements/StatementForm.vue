<template>
  <div class="statement-form">
    <div class="page-header">
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>返回
      </el-button>
      <h2>{{ isEdit ? '编辑对账单' : '新建对账单' }}</h2>
      <div class="header-actions">
        <el-button @click="handlePreview" :disabled="selectedDeliveryOrders.length === 0">
          预览
        </el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">
          {{ isEdit ? '保存' : '创建' }}
        </el-button>
      </div>
    </div>

    <el-card class="form-card" shadow="never" v-loading="loading">
      <el-form ref="formRef" :model="formData" :rules="formRules" label-width="96px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="选择客户" prop="customer_id">
              <el-select
                v-model="formData.customer_id"
                filterable
                remote
                reserve-keyword
                placeholder="请输入客户名称搜索"
                :remote-method="searchCustomers"
                :loading="customerLoading"
                @change="handleCustomerChange"
                style="width: 100%"
              >
                <el-option
                  v-for="item in customerOptions"
                  :key="item.id"
                  :label="item.name"
                  :value="item.id"
                >
                  <span>{{ item.name }}</span>
                  <span v-if="item.contact_person" class="option-subtext">
                    ({{ item.contact_person }})
                  </span>
                </el-option>
              </el-select>
            </el-form-item>
          </el-col>

          <el-col :span="12">
            <el-form-item label="对账期间" prop="period">
              <el-date-picker
                v-model="formData.period"
                type="daterange"
                range-separator="至"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="备注" prop="remark">
          <el-input
            v-model="formData.remark"
            type="textarea"
            rows="3"
            placeholder="请输入备注信息"
          />
        </el-form-item>
      </el-form>

      <div class="section-header">
        <div>
          <h3>已确认送货单</h3>
          <p>选择客户后自动展示该客户所有可对账送货单</p>
        </div>
        <el-button @click="fetchAvailableDeliveryOrders" :disabled="!formData.customer_id">
          刷新
        </el-button>
      </div>

      <div class="selection-summary">
        <span>已选择 <strong>{{ selectedDeliveryOrders.length }}</strong> 张送货单</span>
        <span>金额合计：<strong>¥{{ formatMoney(selectedTotalAmount) }}</strong></span>
      </div>

      <el-table
        :data="availableDeliveryOrders"
        stripe
        border
        v-loading="loadingDeliveryOrders"
        @selection-change="handleSelectionChange"
        ref="deliveryTableRef"
      >
        <el-table-column type="selection" width="55" align="center" />
        <el-table-column prop="order_no" label="送货单号" width="150" />
        <el-table-column prop="order_date" label="送货日期" width="120" />
        <el-table-column prop="total_amount" label="金额" width="130" align="right">
          <template #default="{ row }">
            ¥{{ formatMoney(row.total_amount) }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="getDeliveryOrderStatusType(row.status)" size="small">
              {{ getDeliveryOrderStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" min-width="180" show-overflow-tooltip />
      </el-table>

      <div class="amount-summary">
        <div class="amount-box">
          <div class="label">客户</div>
          <div class="value">{{ selectedCustomer?.name || '-' }}</div>
        </div>
        <div class="amount-box">
          <div class="label">送货单数量</div>
          <div class="value">{{ selectedDeliveryOrders.length }} 张</div>
        </div>
        <div class="amount-box highlight">
          <div class="label">应收合计</div>
          <div class="value">¥{{ formatMoney(selectedTotalAmount) }}</div>
        </div>
      </div>
    </el-card>

    <el-dialog
      v-model="previewVisible"
      title="对账单预览"
      width="800px"
      :close-on-click-modal="false"
    >
      <div class="preview-content">
        <h3>对账单</h3>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="客户">{{ selectedCustomer?.name }}</el-descriptions-item>
          <el-descriptions-item label="对账期间">
            {{ formData.period?.[0] }} 至 {{ formData.period?.[1] }}
          </el-descriptions-item>
          <el-descriptions-item label="送货单数量">{{ selectedDeliveryOrders.length }} 张</el-descriptions-item>
          <el-descriptions-item label="应收合计">
            ¥{{ formatMoney(selectedTotalAmount) }}
          </el-descriptions-item>
        </el-descriptions>
      </div>
      <template #footer>
        <el-button @click="previewVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'
import type { DeliveryOrder, Customer } from '@/types'
import { createStatement, getStatement, updateStatement } from '@/api/statements'
import { getDeliveryOrders } from '@/api/deliveryOrders'
import { getCustomers } from '@/api/customers'

const route = useRoute()
const router = useRouter()
const isEdit = computed(() => !!route.params.statementId)
const statementId = computed(() => Number(route.params.statementId))

const loading = ref(false)
const submitting = ref(false)
const previewVisible = ref(false)

const formRef = ref()
const formData = reactive({
  customer_id: undefined as number | undefined,
  period: [] as string[],
  remark: ''
})

const formRules = {
  customer_id: [{ required: true, message: '请选择客户', trigger: 'change' }],
  period: [{ required: true, message: '请选择对账期间', trigger: 'change' }],
}

const customerLoading = ref(false)
const customerOptions = ref<Customer[]>([])

const selectedCustomer = computed(() => {
  return customerOptions.value.find(c => c.id === formData.customer_id)
})

const searchCustomers = async (query: string) => {
  customerLoading.value = true
  try {
    const res = await getCustomers({ keyword: query, size: 100 })
    customerOptions.value = res.items || []
  } finally {
    customerLoading.value = false
  }
}

const loadingDeliveryOrders = ref(false)
const availableDeliveryOrders = ref<DeliveryOrder[]>([])
const selectedDeliveryOrders = ref<DeliveryOrder[]>([])
const deliveryTableRef = ref()

const selectedTotalAmount = computed(() => {
  return selectedDeliveryOrders.value.reduce((sum, order) => sum + (order.total_amount || 0), 0)
})

const getCurrentMonthPeriod = () => {
  const now = new Date()
  const year = now.getFullYear()
  const month = now.getMonth()
  const start = new Date(year, month, 1)
  const end = new Date(year, month + 1, 0)
  const formatDate = (date: Date) => {
    const yyyy = date.getFullYear()
    const mm = String(date.getMonth() + 1).padStart(2, '0')
    const dd = String(date.getDate()).padStart(2, '0')
    return `${yyyy}-${mm}-${dd}`
  }
  return [formatDate(start), formatDate(end)]
}

const ensureDefaultPeriod = () => {
  if (!formData.period || formData.period.length !== 2) {
    formData.period = getCurrentMonthPeriod()
  }
}

const handleCustomerChange = async () => {
  selectedDeliveryOrders.value = []
  ensureDefaultPeriod()
  await fetchAvailableDeliveryOrders()
}

const fetchAvailableDeliveryOrders = async () => {
  if (!formData.customer_id) return

  loadingDeliveryOrders.value = true
  try {
    const res = await getDeliveryOrders({
      customer_id: formData.customer_id,
      status: 'confirmed',
      size: 100
    })
    availableDeliveryOrders.value = res.items || []
    selectedDeliveryOrders.value = []
  } catch (error) {
    console.error('Failed to fetch delivery orders:', error)
    ElMessage.error('获取送货单列表失败')
  } finally {
    loadingDeliveryOrders.value = false
  }
}

const handleSelectionChange = (selection: DeliveryOrder[]) => {
  selectedDeliveryOrders.value = selection
}

const handlePreview = () => {
  previewVisible.value = true
}

const handleSubmit = async () => {
  ensureDefaultPeriod()
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid || !formData.customer_id || formData.period?.length !== 2) {
    ElMessage.error('请完善对账单信息')
    return
  }

  if (selectedDeliveryOrders.value.length === 0 && !isEdit.value) {
    ElMessage.error('请至少选择一张送货单')
    return
  }

  submitting.value = true
  try {
    const data = {
      customer_id: formData.customer_id,
      period_start: formData.period[0],
      period_end: formData.period[1],
      remark: formData.remark,
      delivery_order_ids: selectedDeliveryOrders.value.map(order => order.id)
    }

    if (isEdit.value && statementId.value) {
      await updateStatement(statementId.value, data)
      ElMessage.success('对账单更新成功')
      router.push(`/statements/${statementId.value}`)
    } else {
      const res = await createStatement(data)
      ElMessage.success('对账单创建成功')
      router.push(`/statements/${res.id}`)
    }
  } catch (error: any) {
    console.error('Failed to save statement:', error)
    ElMessage.error(error.message || `${isEdit.value ? '更新' : '创建'}对账单失败`)
  } finally {
    submitting.value = false
  }
}

const goBack = () => {
  router.back()
}

const formatMoney = (amount?: number) => {
  if (amount === undefined || amount === null) return '0.00'
  return amount.toFixed(2)
}

const getDeliveryOrderStatusType = (status?: string) => {
  const map: Record<string, string> = {
    draft: 'info',
    submitted: 'warning',
    confirmed: 'success',
    reconciled: 'primary',
    cancelled: 'danger'
  }
  return map[status || ''] || 'info'
}

const getDeliveryOrderStatusLabel = (status?: string) => {
  const map: Record<string, string> = {
    draft: '草稿',
    submitted: '已送出',
    confirmed: '已确认',
    reconciled: '已对账',
    cancelled: '已取消'
  }
  return map[status || ''] || status
}

onMounted(() => {
  if (isEdit.value && statementId.value) {
    loadStatementDetail()
  } else {
    formData.period = getCurrentMonthPeriod()
    searchCustomers('')
  }
})

const loadStatementDetail = async () => {
  try {
    loading.value = true
    const res = await getStatement(statementId.value)

    formData.customer_id = res.customer_id
    formData.period = [res.period_start, res.period_end]
    formData.remark = res.remark || ''

    if (res.customer) {
      customerOptions.value = [res.customer]
    }

    await fetchAvailableDeliveryOrders()
    if (res.items && res.items.length > 0) {
      const relatedOrderIds = res.items.map(item => item.delivery_order_id)
      const preselectedOrders = availableDeliveryOrders.value.filter(
        order => relatedOrderIds.includes(order.id)
      )
      selectedDeliveryOrders.value = preselectedOrders
      await nextTick()
      preselectedOrders.forEach(order => {
        deliveryTableRef.value?.toggleRowSelection(order, true)
      })
    }
  } catch (error: any) {
    console.error('Failed to load statement detail:', error)
    ElMessage.error(error.message || '加载对账单详情失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped lang="scss">
.statement-form {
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

    .header-actions {
      display: flex;
      gap: 10px;
    }
  }

  .form-card {
    .option-subtext {
      color: #999;
      margin-left: 10px;
    }

    .section-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin: 22px 0 12px;
      padding-top: 18px;
      border-top: 1px solid #ebeef5;

      h3 {
        margin: 0;
        font-size: 16px;
        font-weight: 600;
      }

      p {
        margin: 6px 0 0;
        color: #909399;
        font-size: 13px;
      }
    }

    .selection-summary {
      display: flex;
      gap: 30px;
      margin-bottom: 12px;
      padding: 10px 12px;
      background: #f5f7fa;
      border-radius: 4px;

      strong {
        color: #409eff;
      }
    }

    .amount-summary {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 16px;
      margin-top: 20px;
      padding-top: 18px;
      border-top: 1px solid #ebeef5;

      .amount-box {
        padding: 14px;
        background: #f5f7fa;
        border-radius: 4px;

        .label {
          color: #606266;
          font-size: 12px;
          margin-bottom: 8px;
        }

        .value {
          color: #303133;
          font-size: 18px;
          font-weight: 700;
        }

        &.highlight .value {
          color: #f56c6c;
          font-size: 22px;
        }
      }
    }
  }
}

.preview-content {
  padding: 20px;

  h3 {
    text-align: center;
    margin: 0 0 20px;
  }
}
</style>
