import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('@/views/login/index.vue'),
      meta: { public: true }
    },
    {
      path: '/',
      name: 'Layout',
      component: () => import('@/views/layout/index.vue'),
      redirect: '/dashboard',
      children: [
        {
          path: 'dashboard',
          name: 'Dashboard',
          component: () => import('@/views/dashboard/index.vue'),
          meta: { title: '首页', icon: 'HomeFilled' }
        },
        {
          path: 'customers',
          name: 'Customers',
          component: () => import('@/views/customers/index.vue'),
          meta: { title: '客户管理', icon: 'UserFilled' }
        },
        {
          path: 'products',
          name: 'Products',
          component: () => import('@/views/products/index.vue'),
          meta: { title: '产品管理', icon: 'Box' }
        },
        {
          path: 'delivery-orders',
          name: 'DeliveryOrders',
          component: () => import('@/views/delivery-orders/index.vue'),
          meta: { title: '送货单管理', icon: 'Document' }
        },
        {
          path: 'statements',
          name: 'Statements',
          component: () => import('@/views/statements/index.vue'),
          meta: { title: '对账管理', icon: 'Money' }
        },
        {
          path: 'inventory',
          name: 'Inventory',
          component: () => import('@/views/inventory/index.vue'),
          meta: { title: '库存管理', icon: 'OfficeBuilding' }
        }
      ]
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'NotFound',
      component: () => import('@/views/error/404.vue')
    }
  ]
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()

  if (to.meta.public) {
    next()
    return
  }

  if (!authStore.token) {
    next('/login')
    return
  }

  next()
})

export default router
