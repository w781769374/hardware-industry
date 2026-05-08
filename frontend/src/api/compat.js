export function normalizeQueryParams(params) {
  if (!params || typeof params !== 'object') return params

  const normalized = { ...params }
  if (normalized.size !== undefined && normalized.page_size === undefined) {
    normalized.page_size = normalized.size
    delete normalized.size
  }

  return normalized
}

export function normalizeApiResponse(data) {
  if (
    data &&
    typeof data === 'object' &&
    Array.isArray(data.data) &&
    data.items === undefined
  ) {
    return {
      ...data,
      items: data.data,
    }
  }

  return data
}
