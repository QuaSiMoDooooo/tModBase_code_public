// src/stores/index.ts
import { createPinia } from 'pinia'
// 如果以后要加持久化插件，在这里 import piniaPluginPersistedstate from 'pinia-plugin-persistedstate'

const pinia = createPinia()

// 这里可以安装插件
// pinia.use(piniaPluginPersistedstate)

export default pinia
