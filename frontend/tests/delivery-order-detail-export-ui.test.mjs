import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const detailSource = readFileSync(resolve(root, 'src/views/deliveryOrders/DeliveryOrderDetail.vue'), 'utf8')
const listSource = readFileSync(resolve(root, 'src/views/deliveryOrders/DeliveryOrderList.vue'), 'utf8')
const apiSource = readFileSync(resolve(root, 'src/api/deliveryOrders.ts'), 'utf8')
const dateTimeSource = readFileSync(resolve(root, 'src/utils/dateTime.ts'), 'utf8')

assert.match(
  dateTimeSource,
  /APP_TIME_ZONE = 'Asia\/Shanghai'[\s\S]*?timeZone:\s*APP_TIME_ZONE/,
  'system date/time helpers should render with a fixed UTC+8 timezone'
)

assert.match(
  detailSource,
  /import { formatDateTime } from '@\/utils\/dateTime'/,
  'delivery order detail should use the shared UTC+8 date/time helper'
)

assert.match(
  detailSource,
  /row\.product\?\.product_code \|\| row\.product\?\.code/,
  'detail product code should use the nested product returned by the API'
)

assert.match(
  detailSource,
  /row\.product\?\.name/,
  'detail product name should use the nested product returned by the API'
)

assert.match(
  detailSource,
  /<el-table-column[^>]*label="单位"[\s\S]*?row\.product\?\.unit/,
  'detail table should show product unit information'
)

assert.match(
  detailSource,
  /row\.amount/,
  'detail table subtotal should render the item amount field'
)

assert.match(
  apiSource,
  /export const exportDeliveryOrderExcel = \(id: number\): Promise<Blob> => {[\s\S]*?`\/delivery-orders\/\$\{id\}\/export-excel`[\s\S]*?responseType:\s*'blob'/,
  'delivery order API should expose a blob export helper'
)

assert.match(
  detailSource,
  /import \{ getDeliveryOrder, cancelDeliveryOrder, exportDeliveryOrderExcel \} from '@\/api\/deliveryOrders'/,
  'delivery order detail should import the export helper'
)

assert.match(
  detailSource,
  /<el-button v-if="canExport" type="success"[\s\S]*?@click="handleExport"[\s\S]*?<Download \/>[\s\S]*?<\/el-button>/,
  'delivery order detail should show an export button for exportable orders'
)

assert.match(
  detailSource,
  /const canExport = computed\(\(\) => \['delivered', 'confirmed', 'reconciled'\]\.includes\(order\.value\.status\)\)/,
  'delivery order detail should allow exporting delivered, confirmed, and reconciled orders'
)

assert.match(
  detailSource,
  /const handleExport = async \(\) => \{[\s\S]*?exportDeliveryOrderExcel\(order\.value\.id\)[\s\S]*?downloadBlob\(blob,/,
  'delivery order detail should download the exported Excel blob'
)

assert.match(
  listSource,
  /v-if="canExport\(row\)"[\s\S]*?@click\.stop="handleExport\(row\)"/,
  'delivery order list should show an export action after the order is sent'
)

assert.match(
  listSource,
  /const canExport = \(row: DeliveryOrder\) => \['delivered', 'confirmed', 'reconciled'\]\.includes\(row\.status\)/,
  'delivered, confirmed, and reconciled delivery orders should be exportable'
)
