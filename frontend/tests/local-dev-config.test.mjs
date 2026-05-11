import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

const projectRoot = resolve(import.meta.dirname, '..', '..')
const frontendRoot = resolve(projectRoot, 'frontend')

const apiClientSource = readFileSync(resolve(frontendRoot, 'src/api/index.ts'), 'utf8')
const backendConfigSource = readFileSync(resolve(projectRoot, 'backend/app/config.py'), 'utf8')
const viteConfigSource = readFileSync(resolve(frontendRoot, 'vite.config.ts'), 'utf8')

assert.match(
  apiClientSource,
  /baseURL:\s*import\.meta\.env\.VITE_API_URL\s*\|\|\s*['"]\/api['"]/,
  'default API client should use the Vite /api proxy to avoid local CORS failures'
)

assert.match(
  backendConfigSource,
  /["']http:\/\/127\.0\.0\.1:3000["']/,
  'backend CORS defaults should allow the documented 127.0.0.1:3000 local URL'
)

assert.match(
  viteConfigSource,
  /VITE_API_PROXY_TARGET\s*\|\|\s*['"]http:\/\/localhost:8000['"]/,
  'Vite local proxy should target the documented backend port 8000 by default'
)
