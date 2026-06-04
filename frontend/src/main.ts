import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import pinia from './stores'
import { vTrack } from './directives/track'

// 1. 样式引入顺序（非常重要：Tailwind/基础样式最先，组件样式最后）


// 2. Vxe UI & Table (按需或全量)
import VxeUI from 'vxe-pc-ui'
import 'vxe-pc-ui/es/style.css'
import VxeUITable from 'vxe-table'
import 'vxe-table/es/style.css'
// 1. 引入 Element Plus
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css' // 必须引入样式，否则组件不可见
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import VxeTable from 'vxe-table'

// 3. 移除 Element Plus (既然要换成 shadcn，就不再全局注册它)
// 如果重构期间还需要兼容，可以暂时保留，但建议逐步剔除

import './style.css'           // 包含 Tailwind v4 和你的 HSL 主题变量
const app = createApp(App)
app.directive('track', vTrack); //  💡 注册为 v-track

// 2. 注册所有图标（可选，方便在 el-cascader 中使用图标）
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.use(pinia)
app.use(router)
app.use(VxeUI)
app.use(VxeUITable)
app.use(ElementPlus)
app.use(VxeTable)

app.mount('#app')
