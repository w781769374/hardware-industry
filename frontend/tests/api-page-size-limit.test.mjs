import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const apiSources = [
  'src/api/deliveryOrders.ts',
  'src/api/inventory.ts',
  'src/api/ledger.ts',
  'src/api/statements.ts'
].map(file => [file, readFileSync(resolve(root, file), 'utf8')])

for (const [file, source] of apiSources) {
  assert.doesNotMatch(
    source,
    /size:\s*1000|page_size:\s*1000/,
    `${file} should not request more than the backend page_size limit`
  )
}

for (const helper of ['getCustomersForLedger', 'getCustomersForStatement']) {
  const source = apiSources.find(([file]) => file === 'src/api/statements.ts')?.[1] || ''
  if (helper === 'getCustomersForLedger') continue
  assert.match(
    source,
    new RegExp(`${helper}[\\s\\S]*return page\\.items \\|\\| page\\.data \\|\\| \\[\\]`),
    `${helper} should return a customer array from the paginated response`
  )
}

const ledgerSource = apiSources.find(([file]) => file === 'src/api/ledger.ts')?.[1] || ''
assert.match(
  ledgerSource,
  /getCustomersForLedger[\s\S]*return page\.items \|\| page\.data \|\| \[\]/,
  'getCustomersForLedger should return a customer array from the paginated response'
)

const inventorySource = apiSources.find(([file]) => file === 'src/api/inventory.ts')?.[1] || ''
assert.match(
  inventorySource,
  /getProductsForInventory[\s\S]*return page\.items \|\| page\.data \|\| \[\]/,
  'getProductsForInventory should return a product array from the paginated response'
)
