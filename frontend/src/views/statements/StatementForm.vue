<template>
  <div class="statement-form">
    <!-- 页面头部 -->
    <div class="page-header">
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>返回
      </el-button>
      <h2>{{ isEdit ? '编辑对账单' : '新建对账单' }}</h2>
      <div class="header-actions">
        <el-button @click="handlePreview" v-if="step === 2">
          预览
        </el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">
          {{ isEdit ? '保存' : '创建' }}
        </el-button>
      </div>
    </div>

    <!-- 步骤条 -->
    <el-steps :active="step" finish-status="success" class="steps">
      <el-step title="选择客户和期间" />
      <el-step title="选择送货单" />
      <el-step title="确认金额" />
    </el-steps>

    <!-- 表单内容 -->
    <el-card class="form-card" shadow="never">
      <!-- 步骤 1: 选择客户和期间 -->
      <div v-if="step === 1" class="step-content">
        <el-form ref="formRef" :model="formData" :rules="formRules" label-width="120px">
          <el-form-item label="选择客户" prop="customer_id">
            <el-select
              v-model="formData.customer_id"
              filterable
              remote
              reserve-keyword
              placeholder="请输入客户名称搜索"
              :remote-method="searchCustomers"
              :loading="customerLoading"
              style="width: 100%"
            >
              <el-option
                v-for="item in customerOptions"
                :key="item.id"
                :label="item.name"
                :value="item.id"
              >
                <span>{{ item.name }}</span>
                <span v-if="item.contact_person" style="color: #999; margin-left: 10px">
                  ({{ item.contact_person }})
                </span>
              </el-option>
            </el-select>
          </el-form-item>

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

          <el-form-item label="期初欠款" prop="opening_balance">
            <el-input-number
              v-model="formData.opening_balance"
              :precision="2"
              :min="0"
              style="width: 100%"
            />
          </el-form-item>

          <el-form-item label="备注" prop="remark">
            <el-input
              v-model="formData.remark"
              type="textarea"
              rows="3"
              placeholder="请输入备注信息"
            />
          </el-form-item>
        </el-form>

        <div class="step-actions">
          <el-button type="primary" @click="goToStep2" :disabled="!canGoToStep2">
            下一步 <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>
      </div>

      <!-- 步骤 2: 选择送货单 -->
      <div v-if="step === 2" class="step-content">
        <div class="selection-summary">
          <el-alert
            title="请选择要包含在对账单中的送货单"
            type="info"
            :closable="false"
            show-icon
          />
          <div class="summary-info">
            <span>已选择 <strong>{{ selectedDeliveryOrders.length }}</strong> 张送货单</span>
            <span>金额合计：<strong>¥{{ formatMoney(selectedTotalAmount) }}</strong></span>
          </div>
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
          <el-table-column prop="order_no" label="送货单号" width="140" />
          <el-table-column prop="order_date" label="送货日期" width="100" />
          <el-table-column prop="total_amount" label="金额" width="120" align="right">
            <template #default="{ row }">
              ¥{{ formatMoney(row.total_amount) }}
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="getDeliveryOrderStatusType(row.status)" size="small">
                {{ getDeliveryOrderStatusLabel(row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="remark" label="备注" min-width="150" show-overflow-tooltip />
        </el-table>

        <div class="step-actions">
          <el-button @click="step = 1">
            <el-icon><ArrowLeft /></el-icon> 上一步
          </el-button>
          <el-button type="primary" @click="goToStep3" :disabled="selectedDeliveryOrders.length === 0">
            下一步 <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>
      </div>

      <!-- 步骤 3: 确认金额 -->
      <div v-if="step === 3" class="step-content">
        <div class="confirmation-summary">
          <h3>对账单信息确认</h3>

          <el-descriptions :column="2" border>
            <el-descriptions-item label="客户">{{ selectedCustomer?.name }}</el-descriptions-item>
            <el-descriptions-item label="对账期间">
              {{ formData.period?.[0] }} 至 {{ formData.period?.[1] }}
            </el-descriptions-item>
            <el-descriptions-item label="送货单数量">{{ selectedDeliveryOrders.length }} 张</el-descriptions-item>
            <el-descriptions-item label="备注">{{ formData.remark || '-' }}</el-descriptions-item>
          </el-descriptions>

          <div class="amount-summary">
            <h4>金额汇总</h4>
            <el-row :gutter="20">
              <el-col :span="6">
                <div class="amount-box">
                  <div class="label">期初欠款</div>
                  <div class="value">¥{{ formatMoney(formData.opening_balance || 0) }}</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="amount-box highlight">
                  <div class="label">本期发生</div>
                  <div class="value">¥{{ formatMoney(selectedTotalAmount) }}</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="amount-box warning">
                  <div class="label">应收合计</div>
                  <div class="value">
                    ¥{{ formatMoney((formData.opening_balance || 0) + selectedTotalAmount) }}
                  </div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="amount-box success">
                  <div class="label">期末欠款</div>
                  <div class="value">
                    ¥{{ formatMoney((formData.opening_balance || 0) + selectedTotalAmount) }}
                  </div>
                </div>
              </el-col>
            </el-row>
          </div>
        </div>

        <div class="step-actions">
          <el-button @click="step = 2">
            <el-icon><ArrowLeft /></el-icon> 上一步
          </el-button>
          <el-button type="primary" @click="handleSubmit" :loading="submitting">
            创建对账单
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- 预览对话框 -->
    <el-dialog
      v-model="previewVisible"
      title="对账单预览"
      width="800px"
      :close-on-click-modal="false"
    >
      <div class="preview-content">
        <h3 style="text-align: center; margin-bottom: 20px;">对 账 单</h3>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="客户">{{ selectedCustomer?.name }}</el-descriptions-item>
          <el-descriptions-item label="对账期间">
            {{ formData.period?.[0] }} 至 {{ formData.period?.[1] }}
          </el-descriptions-item>
          <el-descriptions-item label="期初欠款">¥{{ formatMoney(formData.opening_balance || 0) }}</el-descriptions-item>
          <el-descriptions-item label="本期发生">¥{{ formatMoney(selectedTotalAmount) }}</el-descriptions-item>
          <el-descriptions-item label="应收合计" :span="2">
            <strong>¥{{ formatMoney((formData.opening_balance || 0) + selectedTotalAmount) }}</strong>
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
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, ArrowRight } from '@element-plus/icons-vue'
import type { Statement, DeliveryOrder, Customer } from '@/types'
import { createStatement, getStatement, updateStatement } from '@/api/statements'
import { getDeliveryOrders } from '@/api/deliveryOrders'
import { getCustomers } from '@/api/customers'

const route = useRoute()
const router = useRouter()
const isEdit = computed(() => !!route.params.statementId)
const statementId = computed(() => Number(route.params.statementId))

// 步骤控制
const step = ref(1)
const submitting = ref(false)
const previewVisible = ref(false)

// 表单数据
const formRef = ref()
const formData = reactive({
  customer_id: undefined as number | undefined,
  period: [] as string[],
  opening_balance: 0,
  remark: ''
})

// 表单验证规则
const formRules = {
  customer_id: [{ required: true, message: '请选择客户', trigger: 'change' }],
  period: [{ required: true, message: '请选择对账期间', trigger: 'change' }],
}

// 客户选择
const customerLoading = ref(false)
const customerOptions = ref<Customer[]>([])

const selectedCustomer = computed(() => {
  return customerOptions.value.find(c => c.id === formData.customer_id)
})

const searchCustomers = async (query: string) => {
  if (query.length < 1) return
  customerLoading.value = true
  try {
    const res = await getCustomers({ keyword: query, size: 20 })
    customerOptions.value = res.items || []
  } finally {
    customerLoading.value = false
  }
}

// 送货单选择
const loadingDeliveryOrders = ref(false)
const availableDeliveryOrders = ref<DeliveryOrder[]>([])
const selectedDeliveryOrders = ref<DeliveryOrder[]>([])
const deliveryTableRef = ref()

const selectedTotalAmount = computed(() => {
  return selectedDeliveryOrders.value.reduce((sum, order) => sum + (order.total_amount || 0), 0)
})

const canGoToStep2 = computed(() => {
  return formData.customer_id && formData.period?.length === 2
})

// 方法
const goToStep2 = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  step.value = 2
  await fetchAvailableDeliveryOrders()
}

const fetchAvailableDeliveryOrders = async () => {
  if (!formData.customer_id || formData.period?.length !== 2) return

  loadingDeliveryOrders.value = true
  try {
    const res = await getDeliveryOrders({
      customer_id: formData.customer_id,
      start_date: formData.period[0],
      end_date: formData.period[1],
      status: 'confirmed',
      size: 1000
    })
    availableDeliveryOrders.value = res.items || []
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

const goToStep3 = () => {
  if (selectedDeliveryOrders.value.length === 0) {
    ElMessage.warning('请至少选择一张送货单')
    return
  }
  step.value = 3
}

const handlePreview = () => {
  previewVisible.value = true
}

const handleSubmit = async () => {
  if (!formData.customer_id || formData.period?.length !== 2) {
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
      statement_date: formData.period[1],
      start_date: formData.period[0],
      end_date: formData.period[1],
      total_amount: selectedTotalAmount.value,
      remarks: formData.remark,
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
    ElMessage.error(error.message || (isEdit.value ? '更新' : '创建') + '对账单失败')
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

// 送货单状态相关方法
const getDeliveryOrderStatusType = (status?: string) => {
  const map: Record<string, string> = {
    draft: 'info',
    submitted: 'warning',
    confirmed: 'success',
    cancelled: 'danger'
  }
  return map[status || ''] || 'info'
}

const getDeliveryOrderStatusLabel = (status?: string) => {
  const map: Record<string, string> = {
    draft: '草稿',
    submitted: '已提交',
    confirmed: '已确认',
    cancelled: '已取消'
  }
  return map[status || ''] || status
}

onMounted(() => {
  // 编辑模式下加载数据
  if (isEdit.value && statementId.value) {
    loadStatementDetail()
  }
})

const loadStatementDetail = async () => {
  try {
    loading.value = true
    const res = await getStatement(statementId.value)

    // 填充表单数据
    formData.customer_id = res.customer_id
    formData.period = [res.period_start, res.period_end]
    formData.opening_balance = res.opening_balance
    formData.remark = res.remark || ''

    // 预加载客户选项
    if (res.customer) {
      customerOptions.value = [res.customer]
    }

    // 如果有关联的送货单，加载它们
    if (res.items && res.items.length > 0) {
      await fetchAvailableDeliveryOrders()
      // 预选已关联的送货单
      const relatedOrderIds = res.items.map(item => item.delivery_order_id)
      const preselectedOrders = availableDeliveryOrders.value.filter(
        order => relatedOrderIds.includes(order.id)
      )
      selectedDeliveryOrders.value = preselectedOrders
      // 设置表格选中状态
      preselectedOrders.forEach(order => {
        deliveryTableRef.value?.toggleRowSelection(order, true)
      })
    }

    // 跳转到步骤3（确认页面）
    step.value = 3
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
  }

  .steps {
    margin-bottom: 30px;
  }

  .form-card {
    .step-content {
      min-height: 400px;
    }

    .step-actions {
      display: flex;
      justify-content: center;
      gap: 15px;
      margin-top: 30px;
      padding-top: 20px;
      border-top: 1px solid #ebeef5;
    }

    .selection-summary {
      margin-bottom: 20px;

      .summary-info {
        margin-top: 10px;
        padding: 10px;
        background: #f5f7fa;
        border-radius: 4px;

        span {
          margin-right: 30px;

          strong {
            color: #409eff;
            font-size: 16px;
          }
        }
      }
    }

    .confirmation-summary {
      h3 {
        margin: 0 0 20px 0;
        font-size: 16px;
        font-weight: 600;
      }

      .amount-summary {
        margin-top: 30px;

        h4 {
          margin: 0 0 15px 0;
          font-size: 14px;
          font-weight: 600;
        }

        .amount-box {
          text-align: center;
          padding: 15px;
          background: #f5f7fa;
          border-radius: 4px;

          .label {
            font-size: 12px;
            color: #606266;
            margin-bottom: 8px;
          }

          .value {
            font-size: 18px;
            font-weight: bold;
            color: #303133;

            &.highlight {
              color: #409eff;
            }

            &.warning {
              color: #e6a23c;
            }

            &.success {
              color: #67c23a;
            }

            &.danger {
              color: #f56c6c;
            }
          }
        }
      }
    }
  }
}

.preview-content {
  padding: 20px;
}
</style>
