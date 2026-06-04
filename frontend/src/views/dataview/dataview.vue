<template>
    <div class="min-h-screen bg-slate-50/50 p-4 md:p-8 space-y-6">
        <header class="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div class="space-y-1">
                <h1 class="text-3xl font-bold tracking-tight text-slate-900">Dataset View</h1>
                <p class="text-sm text-slate-500 font-mono">Current: {{ route.query.dataset }}</p>
            </div>
             <!-- 狀態展示：加載中時顯示微型指示器 -->
            <Badge v-if="loading" variant="secondary" class="animate-pulse">Loading Data...</Badge>
        </header>
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <!-- Summary: 使用基於 Lucide 的精緻標題 -->
            <Card class="overflow-hidden border-slate-200 shadow-sm">
                <CardHeader class="flex flex-row items-center gap-2 bg-slate-50/50 border-b py-3 px-4">
                <LayoutDashboard class="w-5 h-5 text-blue-600" />
                <CardTitle class="text-sm font-bold text-slate-700 capitalize tracking-wider">Summary</CardTitle>
                </CardHeader>
                <CardContent class="p-6">
                <!-- 💡 直接傳入處理好的數據 -->
                   <!-- 💡 調試：直接在模板頂部打印，看是否有數據 -->
                    <!-- <pre>{{ formattedSummary }}</pre>  -->
                    <MySummary :items="formattedSummary" :loading="loading" />
                </CardContent>
            </Card>
            <!-- Publication: 改造表格外殼 -->
            <Card class="overflow-hidden border-slate-200 shadow-sm">
                <CardHeader class="flex flex-row items-center gap-2 bg-slate-50/50 border-b py-3 px-4">
                <FileText class="w-5 h-5 text-blue-600" />
                <CardTitle class="text-sm font-bold text-slate-700 capitalize tracking-wider">Publication</CardTitle>
                </CardHeader>
                <CardContent class="p-0">
                <!-- 💡 暫時保留 vxe-table 邏輯，但用 Tailwind 深度定製其外觀 -->
                <div class="publication-table-wrapper">
                    <vxe-table
                    border 
                    :data="rows_pub"
                    :column-config="{ resizable: true }"
                    @cell-click="on_row_click_pub"
                    >
                    <vxe-column field="title" title="Title" min-width="300">
                        <template #default="{ row }">
                        <div class="font-medium text-blue-900 leading-tight">{{ row.title }}</div>
                        </template>
                    </vxe-column>
                    
                    <vxe-column field="author" title="Author" width="180">
                        <template #default="{ row }">
                        <div class="flex flex-col gap-1 text-xs text-slate-500">
                            <!-- 💡 根據後端返回的格式（通常是分號分隔）進行簡單展示 -->
                            <span v-for="(auth, i) in (row.author?.split(';') || [])" :key="i">
                            {{ auth.trim() }}
                            </span>
                        </div>
                        </template>
                    </vxe-column>

                    <vxe-column field="year" title="Year" width="80" align="center" />
                    <vxe-column field="journal" title="Journal" width="150" />
                    <vxe-column field="volume" title="Volume" width="120" />
                    <vxe-column field="issue" title="Issue" width="120" />
                    <vxe-column field="doi" title="DOI" width="120" />
                    <vxe-column field="accession" title="PMID" width="100" align="center">
                        <template #default="{ row }">
                        <Badge variant="outline" class="font-mono font-normal hover:bg-blue-50 cursor-pointer">
                            {{ row.accession }}
                        </Badge>
                        </template>
                    </vxe-column>
                    </vxe-table>
                </div>
                </CardContent>
            </Card>
        </div>
        <!-- 圖表與熱圖區域 -->
        <Card class="border-slate-200 shadow-sm overflow-hidden">
          <CardContent class="p-0">
              <Tabs v-model="activeTab" default-value="abundance" class="w-full">
              <div class="flex flex-col md:flex-row md:items-center justify-between px-6 py-4 border-b bg-slate-50/30">
                  <TabsList class="bg-slate-100/50 border-0 gap-2 p-1">
                  <TabsTrigger 
                    value="abundance" 
                    class="px-8 font-black text-[12px] tracking-tighter transition-all duration-300
                        data-[state=active]:text-primary data-[state=active]:bg-white data-[state=active]:shadow-sm
                        hover:text-accent"
                  >
                    tRNA Abundance
                  </TabsTrigger>
                  <TabsTrigger 
                    value="mismatch" 
                    class="px-8 font-black text-[12px] tracking-tighter transition-all duration-300
                          data-[state=active]:text-primary data-[state=active]:bg-white data-[state=active]:shadow-sm
                          hover:text-accent"
                  >
                    Mismatch Landscape
                  </TabsTrigger>
                  </TabsList>
              <!-- 💡 Top N 选择器现在永远显示在右上角 -->
                <div v-if="activeTab === 'abundance' " class="flex items-center gap-3">
                  <span class="text-[11px] font-bold text-slate-400 uppercase tracking-tighter">Top N Selection:</span>
                  <div class="inline-flex p-1 bg-slate-100/80 rounded-lg gap-1 border border-slate-200/50">
                    <button v-for="n in [5, 10, 20]" :key="n"
                      @click="top = n"
                      :class="[
                          'px-4 py-1 text-xs font-bold rounded transition-all',
                          top === n ? 'bg-white text-blue-600 shadow-sm' : 'text-slate-500 hover:text-slate-900'
                      ]"
                      >
                      Top {{ n }}
                    </button>
                  </div>
                </div>
              </div>

              <TabsContent value="abundance">
                  <DatasetViewPie :series_pie="processedData.pie" :series_stack="processedData.stack" :top="top" />
              </TabsContent>
              
              <TabsContent value="mismatch">
                  <DatasetViewHeatmap 
                    :heatmapData="processedHeatmap"
                    :referenceData="referenceData"
                    :loading="loadingHeatmap"
                    v-model:base="checkedBase"
                    v-model:gap="gap"
                  />
              </TabsContent>
              </Tabs>
          </CardContent>
        </Card>

        <!-- 全量數據表格 -->
        <div class="border rounded-xl bg-white shadow-sm overflow-hidden">
        <!-- <DatasetViewTable :rows="processedData.rows" /> -->
          <TRNAStructureTable :rows="processedData.rows" />
        </div>
    </div>
</template>

<script setup lang="ts">
import { onMounted, ref, watch, onUnmounted, computed } from 'vue';
import { useRoute } from 'vue-router';
import { storeToRefs } from 'pinia';
import { useDebounceFn } from '@vueuse/core';
import { useDataviewStore } from "@/stores/dataviewStore.js";
import { KNOWN_MODIFICATION_RATE } from '@/constants/biology';
// 💡 检查这个路径和名称
import TRNAStructureTable from '@/components/TRNAStructureTable.vue'; 

// 💡 換成 Lucide 圖標，與 Shadcn 最搭
import { LayoutDashboard, FileText, BarChart3, Fingerprint } from 'lucide-vue-next';

// 導入重構後的子組件
import DatasetViewPie from '@/components/DatasetViewPie.vue';
import DatasetViewHeatmap from '@/components/DatasetViewHeatmap.vue';
import DatasetViewTable from '@/components/DatasetViewTable.vue';
import MySummary from '@/components/MySummary.vue';

// Shadcn UI 組件 (確保已安裝: npx shadcn-vue@latest add card tabs badge)
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { tracker } from '@/utils/tracker';



const route = useRoute();
const dataviewStore = useDataviewStore();
// 💡 1. 在顶层定义页面进入时间
const pageStartTime = Date.now(); 

// 调用heatmap
const checkedBase = ref('Overall');
const gap = ref(true);

// 定义当前激活的 TOP N 默认值为 abundance
const activeTab = ref('abundance');




// 1. 解構 Store，保持響應式
const { 
    processedData,
    top,
    loading,
    rows_pub,
    formattedSummary,
    heatmapRawData,
    loadingHeatmap,
} = storeToRefs(dataviewStore);


// 适配参考线数据
const referenceData = computed(() => {
  const speciesCode = (route.query.dataset as string || '').split('_')[1];
  const speciesMap: any = { HSA: 'Homo sapiens', MMU: 'Mus musculus', SCE: 'Saccharomyces cerevisiae' };
  return KNOWN_MODIFICATION_RATE[speciesMap[speciesCode]] || null;
});


// heatmap
// 防抖请求
const debouncedFetch = useDebounceFn(() => {
  const id = route.query.dataset;

  // 💡 只有當 id 存在且是字符串時才發起請求
  if (typeof id === 'string') {
    dataviewStore.fetchHeatmapData(id, checkedBase.value, gap.value);
  } else if (Array.isArray(id) && id[0]) {
    // 💡 處理如果是數組的情況（選配）
    dataviewStore.fetchHeatmapData(id[0], checkedBase.value, gap.value);
  }
}, 300);
watch([checkedBase, gap, () => route.query.dataset], debouncedFetch, { immediate: true });

// DatasetView.vue

// 💡 增加热图数据转换逻辑
const processedHeatmap = computed(() => {
  const items = dataviewStore.heatmapRawData || [];
  // 💡 打印 1：看原始數據到底有沒有回來
  console.log("1. [Adapter] 原始數據量:", items.length);

  if (items.length === 0) {
    return { xLabels: [], yLabels: [], points: [] };
  }

  // 1. 提取所有唯一的 tRNA 名称作为 Y 轴标签
  // const yLabels = [...new Set(items.map(i => i.name))].sort();
    // 💡 1. 修正：提取唯一的名称，但【不使用】 .sort()
  // 这样 yLabels 的顺序将完全遵循后端返回数据的原始顺序
  const yLabels: string[] = [];
  items.forEach(item => {
    if (!yLabels.includes(item.name)) {
      yLabels.push(item.name);
    }
  });

  console.log("2. [Adapter] Y 軸標籤量 (tRNA 數量):", yLabels.length);
  
  // 2. 转换数据为 [xIndex, yIndex, value]
  const points = items.map(item => [
    item.pos_index, 
    yLabels.indexOf(item.name), 
    item.value
  ]);
  // 💡 打印 2：看轉換後的點位
  console.log("3. [Adapter] 轉換後的 points 首項:", points[0]);

  return {
    xLabels: Array.from({ length: 105 }, (_, i) => i + 1),
    yLabels,
    points
  };
});



// 💡 1. 建立一个“正在请求”的标记
let isInitialLoading = false;

// 2. 初始化加載 (包含 Trace ID 邏輯已在 Store 或 http.ts 中處理)
const loadData = async () => {
  const id = route.query.dataset as string;
  if (!id) return;
  // 💡 2. 核心锁：如果 500ms 内已经发过请求且 ID 没变，直接拦截
  if (isInitialLoading && (window as any).lastDatasetId === id) {
    return;
  }

  isInitialLoading = true;
  (window as any).lastDatasetId = id;

  // 开启追踪链路
  (window as any).currentPageTraceId = null;
  
  try {
    await dataviewStore.initAllData(id);
  } finally {
    // 💡 3. 请求完后 500ms 再解锁，彻底防止重复触发
    setTimeout(() => {
      isInitialLoading = false;
    }, 500);
  }
};

// onMounted(loadData);
watch(
  () => route.query.dataset, 
  (newVal, oldVal) => {
    // 💡 只有当 dataset 真正发生变化时才重新加载，避免初始加载时的重复
    if (newVal && newVal !== oldVal) {
      loadData();
    }
  },
  { immediate: true }
);


// 💡 联动：当 Top N 变化时，重新运行 Service 里的加工逻辑
watch(top, (newVal) => {
  console.log(`[UI] Top N changed to: ${newVal}, refreshing charts...`);
  dataviewStore.refreshProcessedData();
});
// 3. 文獻跳轉邏輯
const on_row_click_pub = ({ row }: { row: any }) => {
  if (row?.accession) {
    const url = "https://pubmed.ncbi.nlm.nih.gov/" + row.accession + "/";
    window.open(url, "_blank");
  }
};

// 💡 增加一个深度监听，看看 processedData 到底什么时候变
watch(() => dataviewStore.processedData, (newVal) => {
  console.log("📈 [UI] ProcessedData 变化了！内容:", {
    pieCount: newVal.pie?.length,
    stackCount: newVal.stack?.length,
    rawCount: dataviewStore.rawChartData?.length
  });
}, { deep: true });


onUnmounted(() => {
  const stayTime = Date.now() - pageStartTime; // 在 loadData 里记录 startTime
  tracker.trackEvent('page_view_duration', {
    dataset: route.query.dataset,
    duration: `${stayTime}ms`, 
    traceId: (window as any).currentPageTraceId // 💡 依然复用同一个 TraceID
  });
});

</script>

<style scoped>
/* 深度覆蓋 vxe-table，使其符合 Shadcn 的現代簡約風格 */
.publication-table-wrapper :deep(.vxe-table) {
  font-family: inherit;
  border: none;
}

.publication-table-wrapper :deep(.vxe-table--header-wrapper) {
  background-color: transparent !important;
}

.publication-table-wrapper :deep(.vxe-header--column) {
  background-color: #f8fafc !important;
  font-size: 12px;
  text-transform: none; 
  letter-spacing: 0.05em;
  color: #64748b;
  padding: 12px 0;
  font-weight: 600; /* 加粗一點，彌補不使用大寫的視覺損失 */
}

.publication-table-wrapper :deep(.vxe-body--row) {
  cursor: pointer;
  transition: background-color 0.2s;
}

.publication-table-wrapper :deep(.vxe-body--row:hover) {
  background-color: #f1f5f9 !important;
}

.publication-table-wrapper :deep(.vxe-cell) {
  padding: 0 12px;
}
</style>