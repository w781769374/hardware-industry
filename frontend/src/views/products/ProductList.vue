<template>
  <div class="product-list">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>产品管理</h2>
      <el-button type="primary" @click="handleAdd">
        <el-icon><Plus /></el-icon>新增产品
      </el-button>
    </div>

    <!-- 搜索栏 -->
    <el-card class="search-card" shadow="never">
      <el-form :model="searchForm" inline>
        <el-form-item label="关键词">
          <el-input
            v-model="searchForm.keyword"
            placeholder="产品名称/编码/规格"
            clearable
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="searchForm.category" placeholder="选择分类" clearable>
            <el-option label="五金" value="五金" />
            <el-option label="工具" value="工具" />
            <el-option label="建材" value="建材" />
            <el-option label="其他" value="其他" />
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
        :data="productList"
        stripe
        v-loading="loading"
        @row-click="handleRowClick"
      >
        <el-table-column type="index" width="50" />
        <el-table-column prop="code" label="产品编码" width="120" />
        <el-table-column prop="name" label="产品名称" min-width="150" show-overflow-tooltip />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column prop="specification" label="规格" width="120" show-overflow-tooltip />
        <el-table-column prop="unit" label="单位" width="80" />
        <el-table-column prop="unit_price" label="单价" width="100" align="right">
          <template #default="{ row }">
            ¥{{ row.unit_price }}
          </template>
        </el-table-column>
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
        <el-form-item label="产品编码" prop="code">
          <el-input v-model="form.code" placeholder="请输入产品编码" />
        </el-form-item>
        <el-form-item label="产品名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入产品名称" />
        </el-form-item>
        <el-form-item label="分类" prop="category">
          <el-select v-model="form.category" placeholder="选择分类" style="width: 100%">
            <el-option label="五金" value="五金" />
            <el-option label="工具" value="工具" />
            <el-option label="建材" value="建材" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="规格" prop="specification">
          <el-input v-model="form.specification" placeholder="请输入规格" />
        </el-form-item>
        <el-form-item label="单位" prop="unit">
          <el-select v-model="form.unit" placeholder="选择单位" style="width: 100%">
            <el-option label="个" value="个" />
            <el-option label="件" value="件" />
            <el-option label="箱" value="箱" />
            <el-option label="米" value="米" />
            <el-option label="千克" value="千克" />
            <el-option label="吨" value="吨" />
          </el-select>
        </el-form-item>
        <el-form-item label="单价" prop="unit_price">
          <el-input-number
            v-model="form.unit_price"
            :precision="2"
            :min="0"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="成本价" prop="cost_price">
          <el-input-number
            v-model="form.cost_price"
            :precision="2"
            :min="0"
            controls-position="right"
            style="width: 100%"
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
import type { Product } from '@/types'
import { getProducts, createProduct, updateProduct, deleteProduct } from '@/api/products'

const router = useRouter()

// 搜索表单
const searchForm = reactive({
  keyword: '',
  category: ''
})

// 分页
const pagination = reactive({
  page: 1,
  size: 10,
  total: 0
})

// 列表数据
const productList = ref<Product[]>([])
const loading = ref(false)

// 对话框
const dialogVisible = ref(false)
const dialogTitle = ref('新增产品')
const isEdit = ref(false)
const currentId = ref<number | null>(null)
const submitting = ref(false)

// 表单
const formRef = ref<FormInstance>()
const form = reactive<Partial<Product>>({
  code: '',
  name: '',
  category: '',
  specification: '',
  unit: '',
  unit_price: '',
  cost_price: '',
  remarks: ''
})

// 表单验证规则
const formRules: FormRules = {
  code: [
    { required: true, message: '请输入产品编码', trigger: 'blur' }
  ],
  name: [
    { required: true, message: '请输入产品名称', trigger: 'blur' },
    { min: 2, max: 100, message: '长度在 2 到 100 个字符', trigger: 'blur' }
  ],
  unit: [
    { required: true, message: '请选择单位', trigger: 'change' }
  ],
  unit_price: [
    { required: true, message: '请输入单价', trigger: 'blur' }
  ]
}

// 获取产品列表
const fetchProductList = async () => {
  loading.value = true
  try {
    const res = await getProducts({
      page: pagination.page,
      size: pagination.size,
      keyword: searchForm.keyword || undefined
    })
    productList.value = res.items
    pagination.total = res.total
  } catch (error) {
    console.error('Failed to fetch products:', error)
    ElMessage.error('获取产品列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchProductList()
}

// 重置搜索
const handleReset = () => {
  searchForm.keyword = ''
  searchForm.category = ''
  pagination.page = 1
  fetchProductList()
}

// 分页大小变化
const handleSizeChange = (val: number) => {
  pagination.size = val
  fetchProductList()
}

// 分页页码变化
const handleCurrentChange = (val: number) => {
  pagination.page = val
  fetchProductList()
}

// 新增产品
const handleAdd = () => {
  isEdit.value = false
  currentId.value = null
  dialogTitle.value = '新增产品'

  // 重置表单
  Object.assign(form, {
    code: '',
    name: '',
    category: '',
    specification: '',
    unit: '',
    unit_price: '',
    cost_price: '',
    remarks: ''
  })

  dialogVisible.value = true
}

// 编辑产品
const handleEdit = (row: Product) => {
  isEdit.value = true
  currentId.value = row.id
  dialogTitle.value = '编辑产品'

  // 填充表单
  Object.assign(form, {
    code: row.code,
    name: row.name,
    category: row.category || '',
    specification: row.specification || '',
    unit: row.unit,
    unit_price: row.unit_price,
    cost_price: row.cost_price || '',
    remarks: row.remarks || ''
  })

  dialogVisible.value = true
}

// 删除产品
const handleDelete = async (row: Product) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除产品 "${row.name}" 吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await deleteProduct(row.id)
    ElMessage.success('删除成功')
    fetchProductList()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Failed to delete product:', error)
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
        await updateProduct(currentId.value, form)
        ElMessage.success('更新成功')
      } else {
        await createProduct(form)
        ElMessage.success('创建成功')
      }

      dialogVisible.value = false
      fetchProductList()
    } catch (error) {
      console.error('Failed to save product:', error)
      ElMessage.error('保存失败')
    } finally {
      submitting.value = false
    }
  })
}

// 行点击
const handleRowClick = (row: Product) => {
  router.push(`/products/${row.id}`)
}

onMounted(() => {
  fetchProductList()
})
</script>

<style scoped lang="scss">
.product-list {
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
