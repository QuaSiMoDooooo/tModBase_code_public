import { createRouter, createWebHashHistory, type RouteRecordRaw } from "vue-router";

// 1. 定义 Meta 的 TS 类型（防止拼写错误）
declare module 'vue-router' {
  interface RouteMeta {
    useCard?: boolean;
    title?: string;
    icon?: string;
  }
}

// 2. 定义路由表，使用 RouteRecordRaw 类型
const routes: RouteRecordRaw[] = [
  {
    path: "/",
    redirect: "/home"
  },
  {
    path: "/home",
    name: "Home",
    component: () => import("@/views/home/home.vue"),
    meta: { useCard: false, title: '首页' }
  },
  {
    path: "/dataset",
    name: "Dataset",
    component: () => import("@/views/dataset/dataset.vue"),
    meta: { useCard: false, title: '数据集' }
  },
  {
    path: "/dataset-view",
    component: () => import("@/views/dataview/dataview.vue"),
    meta: { useCard: false, title: '数据集详情页'}
  },
  {
    path: "/dynamics",
    name: "Dynamics",
    component: () => import("@/views/dynamics/dynamics.vue"),
    meta: { useCard: false, title: "Dynamics" }
  },
  {
    path: "/mod2compare",
    name: "Mod2Compare",
    component: () => import("@/views/compare/Mod2Compare.vue"),
    meta: { useCard: false, title: "Mod2Compare" }
  },
  {
    path: "/trna",
    name: "Trna",
    component: () => import("@/views/trna/trnaentry.vue"),
    meta: { useCard: false, title: "tRNAs" }
  },
  {
    path: "/position",
    name: "Position",
    component: () => import("@/views/position/position.vue"),
    meta: { useCard: false, title: "Position" }
  },
  {
    path: "/modification",
    name: "Modification",
    component: () => import("@/views/modification/modificationEntry.vue"),
    meta: { useCard: false, title: "Modifications" }
  },
  {
    path: "/modification-view",
    name: "ModificationView",
    component: () => import("@/views/modificationview/modificationview.vue"),
    meta: { useCard: false, title: "Modification View" }
  },
  {
    path: "/enzyme",
    name: "Enzyme",
    component: () => import("@/views/enzyme/enzymeEntry.vue"),
    meta: { useCard: false, title: "Enzymes" }
  },
  {
    path: "/enzyme-view",
    name: "EnzymeView",
    component: () => import("@/views/enzymeview/enzymeview.vue"),
    meta: { useCard: false, title: "Enzyme View" }
  },
  {
    path: "/mod-to-tsrna",
    name: "ModToTsRNA",
    component: () => import("@/views/modification2TS/modification2TS.vue"),
    meta: { useCard: false, title: "Modification to tsRNA" }
  },
  {
    path: "/mod-to-disease",
    name: "ModToDisease",
    component: () => import("@/views/mod2disease/mod2disease.vue"),
    meta: { useCard: false, title: "Modification to Disease" }
  },
  {
    path: "/mod-to-var",
    name: "ModToVar",
    component: () => import("@/views/modification2Var/modification2Var.vue"),
    meta: { useCard: false, title: "Modification to Variations" }
  },
  {
    path: "/download",
    name: "Download",
    component: () => import("@/views/download/MyDownload.vue"),
    meta: { useCard: false, title: "Download" }
  },
  {
    path: "/about",
    name: "About",
    component: () => import("@/views/about/about.vue"),
    meta: { useCard: false, title: "About" }
  },
  {
    path: "/tutorial",
    name: "Tutorial",
    component: () => import("@/views/tutorial/tutorial.vue"),
    meta: { useCard: false, title: "Tutorial" }
  },
  {
    path: "/ai-agent",
    name: "AIAgent",
    component: () => import("@/views/ai-agent/AIAgent.vue"),
    meta: { useCard: false, title: "AI Assistant" }
  },
  {
    path: '/trna-view',
    component: () => import("@/views/trnaview/trnaview.vue"),
    meta: { useCard: false, title: 'tRNA详情展示'}
  }
//   // ... 其他路由按照这个模式添加 name 和 meta
//   {
//     path: "/download",
//     name: "Download",
//     component: () => import("@/views/download/MyDownload.vue"),
//     meta: { title: '下载中心' }
//   }
];

const router = createRouter({
  history: createWebHashHistory(),
  routes
});

export default router;


// 为什么这样改？RouteRecordRaw[]: 显式声明类型后，
// 如果你在 routes 里写错了属性名（比如把 component 写成了 components），TS 会立刻报错。
// declare module 'vue-router': 这叫类型扩展。它让 meta.useCard 受到类型保护。
// 当你以后在 App.vue 里访问 route.meta.useCard 时，TS 知道它是一个布尔值。
// name 属性: 强烈建议给每个路由加一个唯一的 name。在低代码配置中，跳转路由通过 name 比通过 path 更健壮
