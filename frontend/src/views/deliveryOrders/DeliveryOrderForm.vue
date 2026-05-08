<template>
  <div class="delivery-order-form">
    <!-- 页面标题 -->
    <div class="page-header">
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>返回
      </el-button>
      <h2>{{ isEdit ? '编辑送货单' : '新建送货单' }}</h2>
      <div></div>
    </div>

    <!-- 表单内容 -->
    <el-form
      ref="formRef"
      :model="form"
      :rules="formRules"
      label-width="100px"
      class="order-form"
    >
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
                remote
                :remote-method="searchCustomers"
                :loading="customerLoading"
                style="width: 100%"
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
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remarks">
          <el-input
            v-model="form.remarks"
            type="textarea"
            :rows="2"
            placeholder="请输入备注信息"
          />
        </el-form-item>
      </el-card>

      <!-- 送货明细 -->
      <el-card class="form-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span>送货明细</span>
            <el-button type="primary" @click="addItem">
              <el-icon><Plus /></el-icon>添加产品
            </el-button>
          </div>
        </template>
        <el-table :data="form.items" border stripe>
          <el-table-column type="index" width="50" />
          <el-table-column label="产品" min-width="200">
            <template #default="{ row, $index }">
              <el-form-item
                :prop="`items.${$index}.product_id`"
                :rules="{ required: true, message: '请选择产品' }"
                class="table-form-item"
              >
                <el-select
                  v-model="row.product_id"
                  placeholder="选择产品"
                  filterable
                  remote
                  :remote-method="(query) => searchProducts(query, $index)"
                  :loading="row.loading"
                  @change="(val) => onProductChange(val, $index)"
                  style="width: 100%"
                >
                  <el-option
                    v-for="product in row.productOptions || productOptions"
                    :key="product.id"
                    :label="product.name"
                    :value="product.id"
                  />
                </el-select>
              </el-form-item>
            </template>
          </el-table-column>
          <el-table-column label="规格" width="120">
            <template #default="{ row }">
              {{ row.specification || '-' }}
            </template>
          </el-table-column>
          <el-table-column label="单位" width="80">
            <template #default="{ row }">
              {{ row.unit || '-' }}
            </template>
          </el-table-column>
          <el-table-column label="数量" width="120">
            <template #default="{ row, $index }">
              <el-form-item
                :prop="`items.${$index}.quantity`"
                :rules="{ required: true, message: '必填' }"
                class="table-form-item"
              >
                <el-input-number
                  v-model="row.quantity"
                  :min="1"
                  :precision="0"
                  controls-position="right"
                  style="width: 100%"
                  @change="() => calculateItemAmount($index)"
                />
              </el-form-item>
            </template>
          </el-table-column>
          <el-table-column label="单价" width="120">
            <template #default="{ row, $index }">
              <el-form-item
                :prop="`items.${$index}.unit_price`"
                :rules="{ required: true, message: '必填' }"
                class="table-form-item"
              >
                <el-input-number
                  v-model="row.unit_price"
                  :min="0"
                  :precision="2"
                  controls-position="right"
                  style="width: 100%"
                  @change="() => calculateItemAmount($index)"
                />
              </el-form-item>
            </template>
          </el-table-column>
          <el-table-column label="金额" width="120">
            <template #default="{ row }">
              ¥{{ row.total_amount || '0.00' }}
            </template>
          </el-table-column>
          <el-table-column label="备注" width="150">
            <template #default="{ row }">
              <el-input v-model="row.remarks" placeholder="备注" />
            </template>
          </el-table-column>
          <el-table-column label="操作" width="80">
            <template #default="{ $index }">
              <el-button type="danger" link @click="removeItem($index)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <div class="summary">
          <span>合计金额：</span>
          <span class="total-amount">¥{{ totalAmount }}</span>
        </div>
      </el-card>

      <!-- 操作按钮 -->
      <div class="form-actions">
        <el-button @click="goBack">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">
          保存并提交
        </el-button>
      </div>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Plus, Delete } from '@element-plus/icons-vue'
import type { FormInstance, FormRules } from 'element-plus'
import type { DeliveryOrder, Customer, Product } from '@/types'
import {
  getDeliveryOrder,
  createDeliveryOrder,
  updateDeliveryOrder,
  getCustomersForDelivery,
  getProductsForDelivery
} from '@/api/deliveryOrders'
import { searchCustomers as searchCustomersApi } from '@/api/customers'
import { searchProducts as searchProductsApi } from '@/api/products'

const route = useRoute()
const router = useRouter()

// 判断是新建还是编辑（create表示新建，数字ID表示编辑）
const isEdit = computed(() => route.params.orderId !== 'create' && !!Number(route.params.orderId))
const orderId = computed(() => Number(route.params.orderId))

// 表单引用
const formRef = ref<FormInstance>()

// 表单数据
const form = reactive<{
  customer_id: number | null
  order_date: string
  delivery_date: string
  remarks: string
  items: any[]
}>({
  customer_id: null,
  order_date: new Date().toISOString().split('T')[0],
  delivery_date: '',
  remarks: '',
  items: []
})

// 表单验证规则
const formRules: FormRules = {
  customer_id: [
    { required: true, message: '请选择客户', trigger: 'change' }
  ],
  order_date: [
    { required: true, message: '请选择下单日期', trigger: 'change' }
  ]
}

// 客户和产品选项
const customerOptions = ref<Customer[]>([])
const productOptions = ref<Product[]>([])
const customerLoading = ref(false)

// 提交状态
const submitting = ref(false)

// 计算总金额
const totalAmount = computed(() => {
  return form.items
    .reduce((sum, item) => sum + (parseFloat(item.total_amount) || 0), 0)
    .toFixed(2)
})

// 获取送货单详情
const fetchOrderDetail = async () => {
  if (!isEdit.value || !orderId.value) return

  try {
    const res = await getDeliveryOrder(orderId.value)
    form.customer_id = res.customer_id
    form.order_date = res.order_date
    form.delivery_date = res.delivery_date || ''
    form.remarks = res.remarks || ''

    // 加载明细项
    if (res.items) {
      form.items = res.items.map(item => ({
        product_id: item.product_id,
        product_name: item.product?.name,
        specification: item.product?.specification,
        unit: item.product?.unit,
        quantity: item.quantity,
        unit_price: item.unit_price,
        total_amount: item.total_amount,
        remarks: item.remarks,
        loading: false,
        productOptions: []
      }))
    }
  } catch (error) {
    console.error('Failed to fetch order detail:', error)
    ElMessage.error('获取送货单详情失败')
  }
}

// 加载客户列表
const loadCustomers = async () => {
  try {
    customerLoading.value = true
    const res = await getCustomersForDelivery()
    customerOptions.value = res
  } catch (error) {
    console.error('Failed to load customers:', error)
  } finally {
    customerLoading.value = false
  }
}

// 搜索客户
const searchCustomers = async (query: string) => {
  if (!query) {
    await loadCustomers()
    return
  }
  try {
    customerLoading.value = true
    const res = await searchCustomersApi(query)
    customerOptions.value = res
  } catch (error) {
    console.error('Failed to search customers:', error)
  } finally {
    customerLoading.value = false
  }
}

// 加载产品列表
const loadProducts = async () => {
  try {
    const res = await getProductsForDelivery()
    productOptions.value = res
  } catch (error) {
    console.error('Failed to load products:', error)
  }
}

// 搜索产品
const searchProducts = async (query: string, index: number) => {
  if (!query) return
  form.items[index].loading = true
  try {
    const res = await searchProductsApi(query)
    form.items[index].productOptions = res
  } catch (error) {
    console.error('Failed to search products:', error)
  } finally {
    form.items[index].loading = false
  }
}

// 产品选择变化
const onProductChange = (productId: number, index: number) => {
  const product = productOptions.value.find(p => p.id === productId)
  if (product) {
    form.items[index].product_name = product.name
    form.items[index].specification = product.specification
    form.items[index].unit = product.unit
    form.items[index].unit_price = parseFloat(product.unit_price)
    calculateItemAmount(index)
  }
}

// 计算单项金额
const calculateItemAmount = (index: number) => {
  const item = form.items[index]
  const quantity = parseFloat(item.quantity) || 0
  const price = parseFloat(item.unit_price) || 0
  item.total_amount = (quantity * price).toFixed(2)
}

// 添加明细项
const addItem = () => {
  form.items.push({
    product_id: null,
    product_name: '',
    specification: '',
    unit: '',
    quantity: 1,
    unit_price: 0,
    total_amount: '0.00',
    remarks: '',
    loading: false,
    productOptions: []
  })
}

// 删除明细项
const removeItem = (index: number) => {
  form.items.splice(index, 1)
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value) return

  await formRef.value.validate(async (valid) => {
    if (!valid) return

    if (form.items.length === 0) {
      ElMessage.warning('请至少添加一条明细')
      return
    }

    submitting.value = true
    try {
      const data = {
        customer_id: form.customer_id!,
        order_date: form.order_date,
        delivery_date: form.delivery_date || undefined,
        total_amount: totalAmount.value,
        remarks: form.remarks,
        items: form.items.map(item => ({
          product_id: item.product_id,
          quantity: item.quantity,
          unit_price: item.unit_price.toString(),
          remarks: item.remarks
        }))
      }

      if (isEdit.value && orderId.value) {
        await updateDeliveryOrder(orderId.value, data)
        ElMessage.success('更新成功')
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

// 返回列表
const goBack = () => {
  router.push('/delivery-orders')
}

onMounted(() => {
  loadCustomers()
  loadProducts()
  fetchOrderDetail()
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

  .order-form {
    .form-card {
      margin-bottom: 20px;

      .card-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
      }
    }

    .table-form-item {
      margin-bottom: 0;

      :deep(.el-form-item__error) {
        position: static;
        padding-top: 4px;
      }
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
}
</style>
