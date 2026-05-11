<template>
  <div class="delivery-order-form">
    <div class="page-header">
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>返回
      </el-button>
      <h2>{{ pageTitle }}</h2>
      <div></div>
    </div>

    <el-alert
      v-if="isLocked"
      title="该送货单已确认，不能再修改"
      type="warning"
      show-icon
      :closable="false"
      class="status-alert"
    />

    <el-form ref="formRef" :model="form" :rules="formRules" label-width="100px" class="order-form">
      <el-card class="form-card" shadow="hover">
        <template #header>
          <span>基本信息</span>
        </template>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="客户" prop="customer_id">
              <el-select
                v-model="form.customer_id"
                placeholder="选择客户"
                filterable
                automatic-dropdown
                :disabled="isLocked"
                style="width: 100%"
                @focus="loadCustomers"
                @visible-change="handleCustomerDropdownVisible"
                @change="handleCustomerChange"
              >
                <el-option
                  v-for="customer in customerOptions"
                  :key="customer.id"
                  :label="customer.name"
                  :value="customer.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="下单日期" prop="order_date">
              <el-date-picker
                v-model="form.order_date"
                type="date"
                placeholder="选择日期"
                format="YYYY-MM-DD"
                value-format="YYYY-MM-DD"
                :disabled="isLocked"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="送货日期" prop="delivery_date">
              <el-date-picker
                v-model="form.delivery_date"
                type="date"
                placeholder="选择日期"
                format="YYYY-MM-DD"
                value-format="YYYY-MM-DD"
                :disabled="isLocked"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input
            v-model="form.remark"
            type="textarea"
            :rows="2"
            :disabled="isLocked"
            placeholder="请输入备注信息"
          />
        </el-form-item>
      </el-card>

      <el-card class="form-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span>送货明细</span>
            <el-button :disabled="!form.customer_id || isLocked" @click="reloadCustomerProducts">
              <el-icon><RefreshRight /></el-icon>刷新产品
            </el-button>
          </div>
        </template>
        <el-table :data="form.items" border stripe v-loading="productLoading">
          <el-table-column type="index" width="50" />
          <el-table-column label="产品编码" width="140">
            <template #default="{ row }">{{ row.product_code || '-' }}</template>
          </el-table-column>
          <el-table-column label="产品" min-width="180">
            <template #default="{ row }">{{ row.product_name }}</template>
          </el-table-column>
          <el-table-column label="规格" width="130">
            <template #default="{ row }">{{ row.specification || '-' }}</template>
          </el-table-column>
          <el-table-column label="单位" width="80">
            <template #default="{ row }">{{ row.unit || '-' }}</template>
          </el-table-column>
          <el-table-column label="数量" width="130">
            <template #default="{ row, $index }">
              <el-input-number
                v-model="row.quantity"
                :min="0"
                :precision="3"
                controls-position="right"
                :disabled="isLocked"
                style="width: 100%"
                @change="() => calculateItemAmount($index)"
              />
            </template>
          </el-table-column>
          <el-table-column label="单价" width="130">
            <template #default="{ row, $index }">
              <el-input-number
                v-model="row.unit_price"
                :min="0"
                :precision="2"
                controls-position="right"
                :disabled="isLocked"
                style="width: 100%"
                @change="() => calculateItemAmount($index)"
              />
            </template>
          </el-table-column>
          <el-table-column label="金额" width="120" align="right">
            <template #default="{ row }">¥{{ row.amount }}</template>
          </el-table-column>
          <el-table-column label="备注" width="160">
            <template #default="{ row }">
              <el-input v-model="row.remark" :disabled="isLocked" placeholder="备注" />
            </template>
          </el-table-column>
        </el-table>
        <div class="summary">
          <span>合计金额：</span>
          <span class="total-amount">¥{{ totalAmount }}</span>
        </div>
      </el-card>

      <div class="form-actions">
        <el-button @click="goBack">取消</el-button>
        <el-button v-if="!isLocked" type="primary" @click="handleSubmit" :loading="submitting">
          {{ primaryActionText }}
        </el-button>
      </div>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, RefreshRight } from '@element-plus/icons-vue'
import type { FormInstance, FormRules } from 'element-plus'
import type { Customer, DeliveryOrder, Product } from '@/types'
import {
  getDeliveryOrder,
  createDeliveryOrder,
  updateDeliveryOrder,
  confirmDeliveryOrder,
  getCustomersForDelivery,
  getProductsForDelivery
} from '@/api/deliveryOrders'

interface OrderLine {
  product_id: number
  product_code?: string
  product_name: string
  specification?: string
  unit?: string
  quantity: number
  unit_price: number
  amount: string
  remark?: string
}

const route = useRoute()
const router = useRouter()

const isEdit = computed(() => route.params.orderId !== 'create' && !!Number(route.params.orderId))
const orderId = computed(() => Number(route.params.orderId))
const confirmAfterSave = computed(() => route.query.confirm === '1')

const formRef = ref<FormInstance>()
const customerOptions = ref<Customer[]>([])
const productLoading = ref(false)
const submitting = ref(false)
const orderStatus = ref<DeliveryOrder['status']>('draft')
const today = new Date().toISOString().split('T')[0]

const form = reactive<{
  customer_id: number | null
  order_date: string
  delivery_date: string
  remark: string
  items: OrderLine[]
}>({
  customer_id: null,
  order_date: today,
  delivery_date: today,
  remark: '',
  items: []
})

const formRules: FormRules = {
  customer_id: [{ required: true, message: '请选择客户', trigger: 'change' }],
  order_date: [{ required: true, message: '请选择下单日期', trigger: 'change' }]
}

const isLocked = computed(() => orderStatus.value === 'confirmed')
const pageTitle = computed(() => {
  if (!isEdit.value) return '新建送货单'
  if (confirmAfterSave.value && orderStatus.value === 'delivered') return '最终核对送货单'
  return '编辑送货单'
})
const primaryActionText = computed(() => {
  if (confirmAfterSave.value && orderStatus.value === 'delivered') return '确认并锁定'
  return '保存'
})

const totalAmount = computed(() => {
  return form.items.reduce((sum, item) => sum + (parseFloat(item.amount) || 0), 0).toFixed(2)
})

const productToLine = (product: Product, existing?: Partial<OrderLine>): OrderLine => {
  const quantity = Number(existing?.quantity ?? 0)
  const unitPrice = Number(existing?.unit_price ?? product.unit_price ?? product.selling_price ?? 0)
  return {
    product_id: product.id,
    product_code: product.product_code || product.code,
    product_name: product.name,
    specification: product.specification,
    unit: product.unit,
    quantity,
    unit_price: unitPrice,
    amount: (quantity * unitPrice).toFixed(2),
    remark: existing?.remark || ''
  }
}

const calculateItemAmount = (index: number) => {
  const item = form.items[index]
  const quantity = Number(item.quantity) || 0
  const price = Number(item.unit_price) || 0
  item.amount = (quantity * price).toFixed(2)
}

const loadCustomers = async () => {
  customerOptions.value = await getCustomersForDelivery()
}

const handleCustomerDropdownVisible = async (visible: boolean) => {
  if (visible && customerOptions.value.length === 0) {
    await loadCustomers()
  }
}

const mergeCustomerProducts = async (customerId: number, existingLines: OrderLine[] = []) => {
  productLoading.value = true
  try {
    const products = await getProductsForDelivery(customerId)
    const existingByProductId = new Map(existingLines.map(item => [item.product_id, item]))
    form.items = products.map(product => productToLine(product, existingByProductId.get(product.id)))
  } catch (error) {
    console.error('Failed to load customer products:', error)
    ElMessage.error('加载客户产品失败')
  } finally {
    productLoading.value = false
  }
}

const handleCustomerChange = async (customerId: number) => {
  await mergeCustomerProducts(customerId)
}

const reloadCustomerProducts = async () => {
  if (!form.customer_id) return
  await mergeCustomerProducts(form.customer_id, form.items)
}

const fetchOrderDetail = async () => {
  if (!isEdit.value || !orderId.value) return
  try {
    const res = await getDeliveryOrder(orderId.value)
    orderStatus.value = res.status
    form.customer_id = res.customer_id
    form.order_date = res.order_date?.slice(0, 10)
    form.delivery_date = res.delivery_date?.slice(0, 10) || ''
    form.remark = res.remark || ''
    const existingLines = (res.items || []).map(item => ({
      product_id: item.product_id,
      product_code: item.product?.product_code || item.product?.code,
      product_name: item.product?.name || '',
      specification: item.product?.specification,
      unit: item.product?.unit,
      quantity: Number(item.quantity),
      unit_price: Number(item.unit_price),
      amount: (Number(item.amount) || Number(item.quantity) * Number(item.unit_price)).toFixed(2),
      remark: item.remark || ''
    }))
    await mergeCustomerProducts(res.customer_id, existingLines)
  } catch (error) {
    console.error('Failed to fetch order detail:', error)
    ElMessage.error('获取送货单详情失败')
  }
}

const buildPayload = () => {
  const selectedItems = form.items
    .filter(item => Number(item.quantity) > 0)
    .map(item => ({
      product_id: item.product_id,
      quantity: Number(item.quantity),
      unit_price: String(Number(item.unit_price) || 0),
      remark: item.remark || undefined
    }))

  return {
    customer_id: form.customer_id!,
    order_date: form.order_date,
    delivery_date: form.delivery_date || undefined,
    total_amount: totalAmount.value,
    remark: form.remark,
    items: selectedItems
  }
}

const handleSubmit = async () => {
  if (!formRef.value || isLocked.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    const data = buildPayload()
    if (data.items.length === 0) {
      ElMessage.warning('请至少填写一个产品数量')
      return
    }

    submitting.value = true
    try {
      if (isEdit.value && orderId.value) {
        await updateDeliveryOrder(orderId.value, data)
        if (confirmAfterSave.value && orderStatus.value === 'delivered') {
          await confirmDeliveryOrder(orderId.value)
          ElMessage.success('确认成功')
        } else {
          ElMessage.success('保存成功')
        }
      } else {
        await createDeliveryOrder(data)
        ElMessage.success('创建成功')
      }
      router.push('/delivery-orders')
    } catch (error) {
      console.error('Failed to save order:', error)
      ElMessage.error('保存失败')
    } finally {
      submitting.value = false
    }
  })
}

const goBack = () => {
  router.push('/delivery-orders')
}

onMounted(async () => {
  await loadCustomers()
  if (isEdit.value) {
    await fetchOrderDetail()
  }
})
</script>

<style scoped lang="scss">
.delivery-order-form {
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

  .status-alert {
    margin-bottom: 16px;
  }

  .form-card {
    margin-bottom: 20px;
  }

  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .summary {
    display: flex;
    justify-content: flex-end;
    align-items: center;
    padding: 15px;
    background-color: #f5f7fa;
    margin-top: 15px;
    font-size: 16px;

    .total-amount {
      font-size: 24px;
      font-weight: bold;
      color: #f56c6c;
      margin-left: 10px;
    }
  }

  .form-actions {
    display: flex;
    justify-content: center;
    gap: 20px;
    padding: 20px 0;
  }
}
</style>
