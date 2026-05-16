<template>
  <div class="customer-list">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>客户管理</h2>
      <el-button type="primary" @click="handleAdd">
        <el-icon><Plus /></el-icon>新增客户
      </el-button>
    </div>

    <!-- 搜索栏 -->
    <el-card class="search-card" shadow="never">
      <el-form :model="searchForm" inline>
        <el-form-item label="关键词">
          <el-input
            v-model="searchForm.keyword"
            placeholder="客户名称/联系人/电话"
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
        class="interactive-table"
        :data="customerList"
        stripe
        v-loading="loading"
        @row-click="handleRowClick"
      >
        <el-table-column type="index" width="50" />
        <el-table-column prop="name" label="客户名称" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="field-strong">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="contact" label="联系人" width="100" />
        <el-table-column prop="phone" label="联系电话" width="120">
          <template #default="{ row }">
            <span class="code-link">{{ row.phone || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="address" label="地址" min-width="200" show-overflow-tooltip />
        <el-table-column prop="email" label="邮箱" min-width="150" show-overflow-tooltip />
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click.stop="handleEdit(row)">
              编辑
            </el-button>
            <el-button type="danger" link size="small" @click.stop="handleDelete(row)">
              删除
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

    <!-- 新增/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="600px"
      destroy-on-close
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="formRules"
        label-width="100px"
      >
        <el-form-item label="客户名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入客户名称" />
        </el-form-item>
        <el-form-item label="联系人" prop="contact">
          <el-input v-model="form.contact" placeholder="请输入联系人姓名" />
        </el-form-item>
        <el-form-item label="联系电话" prop="phone">
          <el-input v-model="form.phone" placeholder="请输入联系电话" />
        </el-form-item>
        <el-form-item label="地址" prop="address">
          <el-input
            v-model="form.address"
            type="textarea"
            :rows="2"
            placeholder="请输入地址"
          />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" placeholder="请输入邮箱地址" />
        </el-form-item>
        <el-form-item label="税号" prop="tax_id">
          <el-input v-model="form.tax_id" placeholder="请输入税号" />
        </el-form-item>
        <el-form-item label="银行信息" prop="bank_info">
          <el-input
            v-model="form.bank_info"
            type="textarea"
            :rows="2"
            placeholder="请输入银行开户行及账号"
          />
        </el-form-item>
        <el-form-item label="备注" prop="remarks">
          <el-input
            v-model="form.remarks"
            type="textarea"
            :rows="3"
            placeholder="请输入备注信息"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">
          确定
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search, RefreshRight } from '@element-plus/icons-vue'
import type { FormInstance, FormRules } from 'element-plus'
import type { Customer } from '@/types'
import { getCustomers, createCustomer, updateCustomer, deleteCustomer } from '@/api/customers'

const router = useRouter()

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
const customerList = ref<Customer[]>([])
const loading = ref(false)

// 对话框
const dialogVisible = ref(false)
const dialogTitle = ref('新增客户')
const isEdit = ref(false)
const currentId = ref<number | null>(null)
const submitting = ref(false)

// 表单
const formRef = ref<FormInstance>()
const form = reactive<Partial<Customer>>({
  name: '',
  contact: '',
  phone: '',
  address: '',
  email: '',
  tax_id: '',
  bank_info: '',
  remarks: ''
})

// 表单验证规则
const formRules: FormRules = {
  name: [
    { required: true, message: '请输入客户名称', trigger: 'blur' },
    { min: 2, max: 100, message: '长度在 2 到 100 个字符', trigger: 'blur' }
  ],
  contact: [
    { max: 50, message: '长度不能超过 50 个字符', trigger: 'blur' }
  ],
  phone: [
    { max: 20, message: '长度不能超过 20 个字符', trigger: 'blur' }
  ],
  email: [
    { type: 'email', message: '请输入正确的邮箱地址', trigger: 'blur' }
  ]
}

// 获取客户列表
const fetchCustomerList = async () => {
  loading.value = true
  try {
    const res = await getCustomers({
      page: pagination.page,
      size: pagination.size,
      keyword: searchForm.keyword || undefined
    })
    customerList.value = res.items || []
    pagination.total = res.total
  } catch (error) {
    console.error('Failed to fetch customers:', error)
    ElMessage.error('获取客户列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchCustomerList()
}

// 重置搜索
const handleReset = () => {
  searchForm.keyword = ''
  pagination.page = 1
  fetchCustomerList()
}

// 分页大小变化
const handleSizeChange = (val: number) => {
  pagination.size = val
  fetchCustomerList()
}

// 分页页码变化
const handleCurrentChange = (val: number) => {
  pagination.page = val
  fetchCustomerList()
}

// 新增客户
const handleAdd = () => {
  isEdit.value = false
  currentId.value = null
  dialogTitle.value = '新增客户'

  // 重置表单
  Object.assign(form, {
    name: '',
    contact: '',
    phone: '',
    address: '',
    email: '',
    tax_id: '',
    bank_info: '',
    remarks: ''
  })

  dialogVisible.value = true
}

// 编辑客户
const handleEdit = (row: Customer) => {
  isEdit.value = true
  currentId.value = row.id
  dialogTitle.value = '编辑客户'

  // 填充表单
  Object.assign(form, {
    name: row.name,
    contact: row.contact || '',
    phone: row.phone || '',
    address: row.address || '',
    email: row.email || '',
    tax_id: row.tax_id || '',
    bank_info: row.bank_info || '',
    remarks: row.remarks || ''
  })

  dialogVisible.value = true
}

// 删除客户
const handleDelete = async (row: Customer) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除客户 "${row.name}" 吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await deleteCustomer(row.id)
    ElMessage.success('删除成功')
    fetchCustomerList()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to delete customer:', error)
      ElMessage.error('删除失败')
    }
  }
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value) return

  await formRef.value.validate(async (valid) => {
    if (!valid) return

    submitting.value = true
    try {
      if (isEdit.value && currentId.value) {
        await updateCustomer(currentId.value, form)
        ElMessage.success('更新成功')
      } else {
        await createCustomer({ ...form, name: form.name || '' })
        ElMessage.success('创建成功')
      }

      dialogVisible.value = false
      fetchCustomerList()
    } catch (error) {
      console.error('Failed to save customer:', error)
      ElMessage.error('保存失败')
    } finally {
      submitting.value = false
    }
  })
}

// 行点击
const handleRowClick = (row: Customer) => {
  router.push(`/customers/${row.id}`)
}

onMounted(() => {
  fetchCustomerList()
})
</script>

<style scoped lang="scss">
.customer-list {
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
