import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const formSource = readFileSync(resolve(root, 'src/views/statements/StatementForm.vue'), 'utf8')
const detailSource = readFileSync(resolve(root, 'src/views/statements/StatementDetail.vue'), 'utf8')
const apiSource = readFileSync(resolve(root, 'src/api/statements.ts'), 'utf8')
const typesSource = readFileSync(resolve(root, 'src/types/index.ts'), 'utf8')

assert.doesNotMatch(
  formSource,
  /期初欠款|opening_balance/,
  'statement form should not expose opening balance fields'
)

assert.match(
  formSource,
  /@change="handleCustomerChange"/,
  'selecting a customer should automatically load delivery orders'
)

assert.doesNotMatch(
  formSource,
  /<el-steps|step\s*===\s*[123]|goToStep2|goToStep3|下一步|上一步/,
  'statement creation should be a single-page flow instead of a three-step wizard'
)

assert.match(
  formSource,
  /const handleCustomerChange = async \(\) => \{[\s\S]*await fetchAvailableDeliveryOrders\(\)/,
  'customer selection should immediately refresh available delivery orders'
)

assert.match(
  formSource,
  /status:\s*'confirmed'[\s\S]*size:\s*100/,
  'available delivery orders should be confirmed orders within backend page limits'
)

assert.doesNotMatch(
  formSource,
  /size:\s*1000/,
  'statement form should not request page sizes larger than the backend allows'
)

assert.match(
  formSource,
  /delivery_order_ids:\s*selectedDeliveryOrders\.value\.map\(order => order\.id\)/,
  'statement creation should send the selected delivery order ids'
)

assert.match(
  apiSource,
  /delivery_order_ids:\s*number\[\]/,
  'statement create API should type selected delivery order ids'
)

assert.match(
  typesSource,
  /reconciled/,
  'delivery order status type should include reconciled'
)

assert.match(
  detailSource,
  /const activeStatementId = computed/,
  'statement detail actions should have a resilient active statement id'
)

assert.match(
  detailSource,
  /router\.push\('\/statements'\)/,
  'statement detail back button should return to the statement list instead of relying on browser history'
)

assert.match(
  detailSource,
  /router\.push\(`\/statements\/\$\{id\}\/edit`\)/,
  'statement detail edit should use the loaded statement id when route params are stale'
)
