import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const routerSource = readFileSync(resolve(root, 'src/router/index.ts'), 'utf8')
const listSource = readFileSync(resolve(root, 'src/views/deliveryOrders/DeliveryOrderList.vue'), 'utf8')

const createRouteIndex = routerSource.indexOf("path: '/delivery-orders/create'")
const detailRouteIndex = routerSource.indexOf("path: '/delivery-orders/:orderId'")

assert.notEqual(createRouteIndex, -1, 'delivery order create route should be explicit')
assert.ok(
  createRouteIndex < detailRouteIndex,
  'delivery order create route must be defined before the dynamic detail route'
)

assert.match(
  listSource,
  /<el-table-column\s+prop="order_no"[\s\S]*?<el-link[\s\S]*?@click\.stop="handleView\(row\)"/,
  'delivery order number should be the clickable entry to detail'
)
assert.doesNotMatch(
  listSource,
  /@row-click="handleRowClick"/,
  'clicking the whole table row should not open detail'
)
assert.doesNotMatch(
  listSource,
  /submitDeliveryOrder|handleSubmit|已提交|待确认|submitted/,
  'delivery order approval submit flow should not be present in the list page'
)
