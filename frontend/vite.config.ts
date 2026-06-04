// import { defineConfig } from 'vite'
// import vue from '@vitejs/plugin-vue'
// import tailwindcss from '@tailwindcss/vite'
// import path from 'path' // 引入 path

// export default defineConfig({
//   plugins: [
//     vue(),
//     tailwindcss(),
//   ],
//   resolve: {
//     alias: {
//       // 设置 @ 指向 src 目录
//       '@': path.resolve(__dirname, './src'),
//     },
//   },
// })

import { defineConfig, loadEnv } from 'vite' // 确保导入 loadEnv
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { fileURLToPath, URL } from 'node:url'
import { viteExternalsPlugin } from 'vite-plugin-externals'

export default defineConfig(({ mode }) => {
  // 1. 根据当前模式加载环境变量
  // process.cwd() 获取项目根目录，第二个参数是前缀（默认 VITE_）
  const env = loadEnv(mode, process.cwd());

  return {
    plugins: [
      vue(),
      tailwindcss(),
      viteExternalsPlugin({
      // 告诉 Vite：代码里看到 import from 'd3'，就去用全局的 window.d3 (v3)
      d3: 'd3',
    })
    ],
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url))
      }
    },
    optimizeDeps: {
      // 💡 重点：把 d3 彻底排除，不让 Vite 去碰它，防止报 'document' 错误
      exclude: ['d3'],
      // 💡 包含你新安装的 d3-v7
      include: ['d3-v7']
    },
    server: {
      proxy: {
        // 💡 同時代理 REST 和 GraphQL
        '/api/v1': {
          target: env.VITE_API_TARGET,
          changeOrigin: true,
          // 不再需要 rewrite，因為後端本來就帶 /api/v1
        },
        '/graphql': {
          target: env.VITE_API_TARGET,
          changeOrigin: true,
        },
        '/chat/api': {
          target: env.VITE_API_TARGET,
          changeOrigin: true,
        }
      }
    }
  }
})
