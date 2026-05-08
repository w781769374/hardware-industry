import assert from 'node:assert/strict'

const { normalizeApiResponse, normalizeQueryParams } = await import('../src/api/compat.js')

const response = normalizeApiResponse({
  data: [{ id: 1, name: 'created item' }],
  total: 1,
  page: 1,
  page_size: 20,
  pages: 1,
})

assert.deepEqual(response.items, [{ id: 1, name: 'created item' }])
assert.deepEqual(response.data, [{ id: 1, name: 'created item' }])

const params = normalizeQueryParams({ page: 1, size: 10, keyword: 'abc' })
assert.deepEqual(params, { page: 1, page_size: 10, keyword: 'abc' })

const existingPageSize = normalizeQueryParams({ page: 1, size: 10, page_size: 50 })
assert.deepEqual(existingPageSize, { page: 1, size: 10, page_size: 50 })
