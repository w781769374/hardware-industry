import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const deliveryFormSource = readFileSync(resolve(root, 'src/views/deliveryOrders/DeliveryOrderForm.vue'), 'utf8')
const productListSource = readFileSync(resolve(root, 'src/views/products/ProductList.vue'), 'utf8')
const deliveryApiSource = readFileSync(resolve(root, 'src/api/deliveryOrders.ts'), 'utf8')
const customersForDeliverySource = deliveryApiSource.match(
  /export const getCustomersForDelivery = async \(\): Promise<Customer\[]> => {[\s\S]*?^}/m
)?.[0] || ''

assert.match(
  deliveryFormSource,
  /const today = new Date\(\)\.toISOString\(\)\.split\('T'\)\[0\]/,
  'delivery order form should define today once for default dates'
)

assert.match(
  deliveryFormSource,
  /delivery_date:\s*today/,
  'delivery date should default to today while remaining editable'
)

assert.match(
  deliveryFormSource,
  /@visible-change="handleCustomerDropdownVisible"/,
  'delivery customer select should load customers when the dropdown opens'
)

assert.match(
  deliveryFormSource,
  /automatic-dropdown/,
  'delivery customer select should open its dropdown when focused'
)

assert.match(
  deliveryFormSource,
  /@focus="loadCustomers"/,
  'delivery customer select should load customers when focused'
)

assert.match(
  productListSource,
  /@visible-change="handleCustomerDropdownVisible"/,
  'product customer select should load customers when the dropdown opens'
)

assert.match(
  productListSource,
  /automatic-dropdown/,
  'product customer selects should open their dropdowns when focused'
)

assert.match(
  productListSource,
  /@focus="loadCustomers"/,
  'product customer selects should load customers when focused'
)

assert.match(
  productListSource,
  /<el-form-item label="[^"]*" prop="customer_id">[\s\S]*?:teleported="false"/,
  'product dialog customer select should render its dropdown inside the dialog'
)

assert.match(
  productListSource,
  /const ensureCustomersLoaded = async \(\) => {[\s\S]*?await loadCustomers\(\)[\s\S]*?}/,
  'product dialog should have an explicit customer loading guard'
)

assert.match(
  productListSource,
  /const handleAdd = \(\) => {[\s\S]*?dialogVisible\.value = true[\s\S]*?void ensureCustomersLoaded\(\)/,
  'opening the product dialog should not wait for customer loading before showing it'
)

assert.match(
  customersForDeliverySource,
  /params:\s*{\s*size:\s*100\s*}/,
  'customer dropdown requests should stay within the backend page_size limit'
)

assert.doesNotMatch(
  customersForDeliverySource,
  /size:\s*1000/,
  'customer dropdown requests should not ask for more than the backend allows'
)
