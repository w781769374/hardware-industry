import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('@/views/LoginView.vue'),
      meta: { public: true }
    },
    {
      path: '/',
      name: 'Layout',
      component: () => import('@/layouts/MainLayout.vue'),
      redirect: '/dashboard',
      children: [
        {
          path: '/dashboard',
          name: 'Dashboard',
          component: () => import('@/views/DashboardView.vue'),
          meta: { title: '仪表盘', icon: 'Dashboard' }
        },
        {
          path: '/customers',
          name: 'Customers',
          component: () => import('@/views/customers/CustomerList.vue'),
          meta: { title: '客户管理', icon: 'User' }
        },
        {
          path: '/customers/:id',
          name: 'CustomerDetail',
          component: () => import('@/views/customers/CustomerDetail.vue'),
          meta: { title: '客户详情', hidden: true }
        },
        {
          path: '/suppliers',
          name: 'Suppliers',
          component: () => import('@/views/suppliers/SupplierList.vue'),
          meta: { title: '供应商管理', icon: 'Shop' }
        },
        {
          path: '/suppliers/:id',
          name: 'SupplierDetail',
          component: () => import('@/views/suppliers/SupplierDetail.vue'),
          meta: { title: '供应商详情', hidden: true }
        },
        {
          path: '/products',
          name: 'Products',
          component: () => import('@/views/products/ProductList.vue'),
          meta: { title: '产品管理', icon: 'Goods' }
        },
        {
          path: '/products/:id',
          name: 'ProductDetail',
          component: () => import('@/views/products/ProductDetail.vue'),
          meta: { title: '产品详情', hidden: true }
        },
        {
          path: '/inventory',
          name: 'Inventory',
          component: () => import('@/views/inventory/InventoryList.vue'),
          meta: { title: '库存管理', icon: 'Box' }
        },
        {
          path: '/delivery-orders',
          name: 'DeliveryOrders',
          component: () => import('@/views/deliveryOrders/DeliveryOrderList.vue'),
          meta: { title: '送货单管理', icon: 'Document' }
        },
        {
          path: '/delivery-orders/create',
          name: 'DeliveryOrderCreate',
          component: () => import('@/views/deliveryOrders/DeliveryOrderForm.vue'),
          meta: { title: '新建送货单', hidden: true }
        },
        {
          path: '/delivery-orders/:orderId',
          name: 'DeliveryOrderDetail',
          component: () => import('@/views/deliveryOrders/DeliveryOrderDetail.vue'),
          meta: { title: '送货单详情', hidden: true }
        },
        {
          path: '/delivery-orders/:orderId/edit',
          name: 'DeliveryOrderEdit',
          component: () => import('@/views/deliveryOrders/DeliveryOrderForm.vue'),
          meta: { title: '编辑送货单', hidden: true }
        },
        {
          path: '/statements',
          name: 'Statements',
          component: () => import('@/views/statements/StatementList.vue'),
          meta: { title: '对账单管理', icon: 'List' }
        },
        {
          path: '/statements/create',
          name: 'StatementCreate',
          component: () => import('@/views/statements/StatementForm.vue'),
          meta: { title: '新建对账单', hidden: true }
        },
        {
          path: '/statements/:statementId',
          name: 'StatementDetail',
          component: () => import('@/views/statements/StatementDetail.vue'),
          meta: { title: '对账单详情', hidden: true }
        },
        {
          path: '/statements/:statementId/edit',
          name: 'StatementEdit',
          component: () => import('@/views/statements/StatementForm.vue'),
          meta: { title: '编辑对账单', hidden: true }
        },
        {
          path: '/ledger',
          name: 'Ledger',
          component: () => import('@/views/ledger/LedgerList.vue'),
          meta: { title: '往来账', icon: 'Money' }
        }
      ]
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'NotFound',
      component: () => import('@/views/NotFoundView.vue')
    }
  ]
})

router.beforeEach((to, _from, next) => {
  const userStore = useUserStore()

  if (to.meta.public) {
    if (userStore.token) {
      next('/')
    } else {
      next()
    }
    return
  }

  if (!userStore.token) {
    next('/login')
    return
  }

  next()
})

export default router
