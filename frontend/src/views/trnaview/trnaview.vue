<template>
  <div class="trna-view-page p-6 bg-slate-50 min-h-screen space-y-6">

    <!-- 1. 页面顶部 Header -->
    <!-- 1. 顶部 Header -->
    <header class="flex justify-between items-center bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
      <div class="flex items-center gap-6">
        <!-- SVG 图标块 -->
        <div class="hidden sm:flex p-2 bg-indigo-50/50 rounded-xl border border-indigo-100/50 shadow-inner">

          <svg width="48" height="48" viewBox="0 0 600 550" class="trna-icon-svg">
            <defs>
              <linearGradient id="tRNA-grad" x1="0%" y1="0%" x2="100%" y2="100%">
                <!-- 💡 修正：起点使用标准主色 (祖母绿) -->
                <stop offset="0%" style="stop-color: hsl(var(--primary))" />
                <!-- 💡 修正：终点使用主色稍微变暗/变浅的效果，而不是引用紫色的 accent -->
                <stop offset="100%" style="stop-color: hsl(var(--primary) / 0.7)" />
              </linearGradient>
            </defs>
            <path 
              d="M 263 10 L 263 37 L 263 64 L 263 91 L 263 118 L 263 144 L 263 172 L 263 198 C 247 221, 226 240, 200 253 L 173 253 L 146 253 L 120 253 C 102 236, 81 223, 57 221 C 33 230, 16 248, 10 273 C 16 300, 32 318, 56 327 C 80 325, 102 312, 120 298 L 146 298 L 173 298 L 200 298 C 222 314, 236 335, 236 362 L 236 388 L 236 416 L 236 441 C 225 463, 220 487, 234 509 C 259 521, 282 511, 297 488 C 291 464, 282 441, 282 416 L 282 388 L 282 362 L 282 335 L 281 310 C 308 319, 336 329, 348 306 C 333 286, 328 260, 355 260 L 382 260 L 409 260 L 437 260 C 461 271, 485 276, 507 261 C 518 236, 507 213, 484 199 C 461 205, 437 214, 409 214 L 382 214 L 355 214 L 328 214 C 309 198, 309 172, 309 144 L 309 118 L 309 91 L 309 64 L 309 37 L 309 10" 
              fill="none" 
              stroke="url(#tRNA-grad)" 
              stroke-width="30" 
              stroke-linecap="round" 
              stroke-linejoin="round"
            />
          </svg>

        </div>
        
        <div class="space-y-1">
          <h1 class="text-2xl font-black text-slate-900 tracking-tight leading-none">{{ queryParams.name }}</h1>
          <div class="flex items-center gap-2">
            <span class="text-sm text-slate-400 font-medium italic">{{ queryParams.spec }}</span>
          </div>
        </div>
      </div>

      <div class="flex flex-col items-end gap-1.5">
        <el-tag effect="plain" round class="border-indigo-100 text-indigo-700 font-bold bg-indigo-50/50 px-4 h-8">{{ queryParams.dataset }}</el-tag>
      </div>
    </header>

    <!-- 布局层级 -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- 模块 1: Summary -->
      <section class="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden flex flex-col">
        <div class="py-3 bg-slate-50/30 flex items-center border-l-4 border-indigo-600 aliged-header">
          <h2 class="text-[14px] font-black tracking-[0.2em] text-slate-700">Summary</h2>
        </div>
        <div class="p-0">
           <MySummary :items="summaryItems" :loading="loading" />
        </div>
      </section>

      <!-- 模块 2: tRNA Structure -->
      <section class="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden flex flex-col">
        <div class="py-3 bg-slate-50/30 flex items-center border-l-4 border-emerald-500 aliged-header">
          <h2 class="text-[13px] font-black tracking-[0.2em] text-slate-700">tRNA Structure</h2>
        </div>
        <div class="p-6 min-h-[450px] flex items-center justify-center relative" v-loading="loadingStr">
          <MyStructure 
            v-if="structureData" 
            :data="structureData" 
            :has-modified-data="hasModifiedData" 
          />
          <el-empty v-else description="No structural data available" />
        </div>
      </section>
    </div>

    <section class="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden flex flex-col">
      <div class="py-3 bg-slate-50/30 flex items-center border-l-4 border-amber-500 aliged-header">
        <ListTree class="w-4 h-4 text-amber-500 mr-2" />
        <h2 class="text-[14px] font-black tracking-[0.2em] text-slate-700">Sequence</h2>
      </div>
      
      <div class="p-6" v-loading="loadingStr">
        <!-- 💡 使用 Element Plus Descriptions 并应用等宽字体 -->
        <el-descriptions :column="1" border class="sequence-kv-table">
          <el-descriptions-item 
            v-for="item in kvItems" 
            :key="item.title"
            :label="item.title"
            label-class-name="desc-label"
          >
            <span class="monospace-text">{{ item.value || 'N/A' }}</span>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </section>

    <!-- 第三层：4 Charts (联动大组件) -->
    <section class="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden flex flex-col">
      <div class="py-3 bg-slate-50/30 flex items-center border-l-4 border-indigo-600 aliged-header">
        <BarChart3 class="w-4 h-4 text-indigo-600 mr-2" />
        <h2 class="text-[14px] font-black tracking-[0.2em] text-slate-700">tRNA Analysis Charts</h2>
      </div>
      <div class="p-6">
        <TrnaViewCharts :trna-name="queryParams.name" :default-dataset="queryParams.dataset" />
      </div>
    </section>

  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue';
import { useTRNASummary } from '@/hooks/useTRNASummary';
import { useTRNAStructure } from '@/hooks/useTRNAStructure'; // 💡 引入新 Hook
import MySummary from '@/components/MySummary.vue';
import MyStructure from '@/components/MyStructure.vue'; // 💡 引入新组件
import TrnaViewCharts from '@/components/TrnaViewCharts.vue';
import { useDataviewStore } from '@/stores/dataviewStore';
import { BarChart3, ListTree } from 'lucide-vue-next';


const { loading, summaryItems, queryParams, initData: initSum } = useTRNASummary();
const { structureData, loading: loadingStr, hasModifiedData, kvItems } = useTRNAStructure();
const store = useDataviewStore();

onMounted(async () => {
  // 💡 并发初始化
  await Promise.all([
    initSum(),
    store.fetchTrnaStructure(queryParams.value.spec, queryParams.value.name)
  ]);
});
</script>

<style scoped>
.trna-view-page {
  /* 💡 移除原本的 hex 定义，改用全局点状装饰色 */
  background-image: radial-gradient(hsl(var(--muted-foreground) / 0.2) 0.5px, transparent 0.5px);
  background-size: 32px 32px;
}

/* 图标外层方块 */
.trna-icon-wrapper {
  background-color: hsl(var(--primary) / 0.05); /* 极浅的绿 */
  border: 1px solid hsl(var(--primary) / 0.15); /* 淡淡的边框 */
}

/* 💡 核心对齐：手动控制 Padding 以对齐下方 MySummary 的 Label */
.aliged-header {
  padding-left: 1rem; /* 16px，对应下面的文字起始线 */
}

.trna-icon-svg {
  /* 💡 阴影也改成主色调的发光 */
  filter: drop-shadow(0 2px 4px hsl(var(--primary) / 0.25));
}

.sequence-kv-table :deep(.desc-label) {
  width: 200px !important;
  font-weight: 800 !important;
  color: #475569 !important;
  background-color: #f8fafc !important;
  text-transform: uppercase;
  font-size: 11px;
  letter-spacing: 0.05em;
}

.monospace-text {
  /* 💡 生信必备：等宽字体确保序列对齐，防止 I 和 W 宽度不等 */
  font-family: 'ui-monospace', 'SFMono-Regular', 'Menlo', 'Monaco', 'Consolas', 'Liberation Mono', 'Courier New', monospace;
  font-size: 14px;
  color: #1e293b;
  word-break: break-all; /* 防止长序列撑破布局 */
  line-height: 1.6;
}

</style>
