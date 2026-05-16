<template>
  <router-view />
</template>

<script setup lang="ts">
// App root component
</script>

<style lang="scss">
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body, #app {
  height: 100%;
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB',
    'Microsoft YaHei', Arial, sans-serif;
  color: #1f2937;
  background: #f4f6fa;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}

:root {
  --app-primary: #2563eb;
  --app-primary-soft: #eff6ff;
  --app-border: #e5eaf3;
  --app-muted: #6b7280;
  --app-heading: #111827;
  --app-surface: #ffffff;
  --app-danger: #dc2626;
  --app-warning: #d97706;
  --app-success: #059669;
  --app-shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
}

.el-card {
  border: 1px solid var(--app-border);
  border-radius: 8px;
  box-shadow: var(--app-shadow-sm);
}

.page-header {
  min-height: 40px;
  gap: 16px;

  h2 {
    color: var(--app-heading);
    line-height: 1.25;
  }
}

.search-card {
  border-color: #dfe6f2;
  background: linear-gradient(180deg, #ffffff 0%, #fbfdff 100%);

  .el-card__body {
    padding: 16px 18px 4px;
  }

  .el-form {
    display: flex;
    flex-wrap: wrap;
    gap: 0 12px;
  }

  .el-form-item {
    margin-right: 0;
    margin-bottom: 12px;
  }

  .el-input,
  .el-select,
  .el-date-editor {
    min-width: 220px;
  }

  .el-form-item:last-child {
    margin-left: auto;
  }
}

.table-card {
  .el-card__body {
    padding: 8px 0 16px;
  }

  .el-table {
    --el-table-header-bg-color: #f8fafc;
    --el-table-header-text-color: #475569;
    --el-table-row-hover-bg-color: #f0f7ff;
    font-size: 14px;
  }

  .el-table th.el-table__cell {
    font-weight: 700;
  }

  .el-table .cell {
    line-height: 1.45;
  }
}

.interactive-table .el-table__row {
  cursor: pointer;
}

.stats-row {
  row-gap: 16px;

  .el-card {
    position: relative;
    overflow: hidden;
  }

  .el-card::before {
    content: '';
    position: absolute;
    left: 0;
    top: 0;
    bottom: 0;
    width: 4px;
    background: var(--app-primary);
  }

  .el-col:nth-child(2) .el-card::before {
    background: var(--app-warning);
  }

  .el-col:nth-child(3) .el-card::before {
    background: var(--app-success);
  }

  .el-col:nth-child(4) .el-card::before {
    background: var(--app-danger);
  }
}

.stat-item {
  min-height: 82px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: flex-start;
  text-align: left;

  .stat-value {
    font-variant-numeric: tabular-nums;
    letter-spacing: 0;
  }

  .stat-label {
    margin-top: 4px;
  }
}

.field-strong {
  color: var(--app-heading);
  font-weight: 700;
}

.field-secondary {
  color: var(--app-muted);
}

.code-link {
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.amount {
  color: var(--app-heading);
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.amount-success {
  color: var(--app-success) !important;
}

.amount-warning {
  color: var(--app-warning) !important;
}

.amount-danger {
  color: var(--app-danger) !important;
}

.pagination-container {
  padding: 0 16px;
}

@media (max-width: 768px) {
  .page-header {
    align-items: flex-start;
    flex-direction: column;
  }

  .search-card {
    .el-form,
    .el-form-item,
    .el-input,
    .el-select,
    .el-date-editor {
      width: 100%;
      min-width: 0;
    }

    .el-form-item:last-child {
      margin-left: 0;
    }
  }
}
</style>
