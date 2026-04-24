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
          path: '/products',
          name: 'Products',
          component: () => import('@/views/products/ProductList.vue'),
          meta: { title: '产品管理', icon: 'Goods' }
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
          path: '/delivery-orders/:id',
          name: 'DeliveryOrderDetail',
          component: () => import('@/views/deliveryOrders/DeliveryOrderDetail.vue'),
          meta: { title: '送货单详情', hidden: true }
        },
        {
          path: '/statements',
          name: 'Statements',
          component: () => import('@/views/statements/StatementList.vue'),
          meta: { title: '对账单管理', icon: 'List' }
        },
        {
          path: '/ledger',
          name: 'Ledger',
          component: () => import('@/views/ledger/LedgerList.vue'),
          meta: { title: '分类账', icon: 'Money' }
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

// 路由守卫
router.beforeEach((to, from, next) => {
  const userStore = useUserStore()

  // 如果是公开路由，直接放行
  if (to.meta.public) {
    // 如果已登录，跳转到首页
    if (userStore.token) {
      next('/')
    } else {
      next()
    }
    return
  }

  // 检查是否已登录
  if (!userStore.token) {
    next('/login')
    return
  }

  next()
})

export default router
