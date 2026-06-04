<!-- src/components/common/DataTableMaster.vue -->

<template>
    <!-- 外层容器：自洽的布局样式，解决你说的 Dataset.vue 外层包 div 的痛点 -->
  <div :class="cn(
    'w-full flex flex-col gap-6 bg-background',
    isFullPage ? 'p-4 md:p-8 min-h-screen' : 'p-0',
    animate && 'animate-in fade-in slide-in-from-bottom-3 duration-700'
  )">
        <!-- 核心：根据 layout 数组定义的顺序进行循环渲染 -->
    <template v-for="section in config.layout" :key="section">
      <!-- 1. header标题区插槽 -->
      <slot v-if="section === 'header'" name="header">
        <div class="flex items-center gap-4 ml-1 mb-2">
          <div class="p-3 bg-primary/10 rounded-2xl shadow-sm border border-primary/5">
            <component :is="PageIcon" class="w-7 h-7 text-primary" />
          </div>
          <div>
            <h1 class="text-3xl font-black text-primary tracking-tighter uppercase leading-none">
              {{ config.labels.title }}
            </h1>
            <p v-if="config.labels.description" class="text-[13px] text-muted-foreground font-medium tracking-wide mt-2">
              {{ config.labels.description }}
            </p>
          </div>
        </div>
      </slot>
      <!-- B. 快速筛选区 (Quick Filter Sector) -->
      <!-- 2. Filter过滤器插槽 -->
      <slot v-else-if="section === 'filter'" name="filter">
        <Card class="border-none shadow-none bg-muted/30 rounded-2xl overflow-hidden">
          <CardHeader class="pb-1 px-6 pt-5">
            <CardTitle class="text-[13px] font-black flex items-center gap-2 text-primary/60 tracking-[0.2em]">
              <Filter class="w-3.5 h-3.5" /> Quick Filter
            </CardTitle>
          </CardHeader>
          <CardContent class="px-6 pb-4 pt-1.5">
            <div class="flex flex-wrap gap-10 items-end">
              <BioCascader 
                :label="config.labels.filterFirst"
                :model-value="selectedFirst"
                @update:model-value="val => emit('update:selectedFirst', val)"
                :options="config.filterOptions.first"
              />
              <BioCascader 
                :label="config.labels.filterSecond"
                :model-value="selectedSecond"
                @update:model-value="val => emit('update:selectedSecond', val)"
                :options="config.filterOptions.second"
              />
            </div>
          </CardContent>
        </Card>
      </slot>
      <!-- 3. 导出/操作区插槽 -->
      <slot v-else-if="section === 'actions' && config.features.exportEnabled" name="actions">
        <div v-if="config.features.exportEnabled" class="flex flex-col gap-4 -mt-1">
          <div class="relative flex items-center py-1">
            <div class="flex-grow border-t border-border/60"></div>
            <span class="flex-shrink mx-4 text-[13px] font-bold text-muted-foreground/60 tracking-widest">
              Data Export & Show
            </span>
          </div>
          <div class="flex gap-3 px-1">
            <Button @click="exportToCSV(tableData, `${config.features.exportFilename}_all.csv`)" variant="default" class="rounded-xl px-6 font-bold shadow-md">
              <Download class="w-4 h-4 mr-2" /> Download All CSV
            </Button>
            <Button @click="exportToCSV(filteredData, `${config.features.exportFilename}_filtered.csv`)" variant="outline" class="rounded-xl px-6 font-bold">
              <ArrowDownToLine class="w-4 h-4 mr-2 text-primary" /> Download Filtered CSV
            </Button>
          </div>
        </div>
      </slot>

      <!-- 4. 表格区插槽 -->
      <slot v-else-if="section === 'table'" name="table">
        <div class="mt-1 rounded-xl border border-border/40 shadow-sm overflow-hidden bg-card">
          <CommonTable 
            :columns="config.columns"
            :data="filteredData"
            :search-forms="searchForms"
            :loading="loading"
            @cell-click="e => emit('cell-click', e)"
            @search="emit('search')"
            @sort="e => emit('sort', e)"
          />
        </div>
      </slot>
    </template>
  </div>
</template>
<script setup lang="ts">
import { computed, watch } from 'vue';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import * as Icons from 'lucide-vue-next' // 引入所有图标用于动态渲染
import { Button } from '@/components/ui/button'

import BioCascader from './BioCascader.vue'
import CommonTable from './CommonTable.vue'
import { exportToCSV } from '@/utils/export'
import { tracker } from '@/utils/tracker';
import type { TableMasterConfig, TableSection } from '@/types/datatablemaster';
import { cn } from '@/lib/utils';
import { 
  Filter, 
  Download, 
  ArrowDownToLine, // 👈 确保这里有这一行
  Search,
  Database // 如果标题区用了 Database 也要加上
} from 'lucide-vue-next'




// --- 1. 定义 Props：核心是一份 Config 协议 ---
const props = withDefaults(defineProps<{
  // 1. 允许用户自定义筛选器的标题
  config: TableMasterConfig; // 蓝图配置
  // 2 表格数据与列配置
  tableData: any[],    // 原始全量数据
  filteredData: any[], // 筛选后的数据
  selectedFirst: any[];                // 第一个级联筛选器的绑定值
  selectedSecond: any[];               // 第二个级联筛选器的绑定值
//   searchForms: any,
  searchForms: Record<string, string>  // 表格搜索表单
  loading?: boolean,

  // 未来大项目预留: 布局开关
  isFullPage?: boolean;   // 是否作为独立页面展示(带内边距和背景)
  animate?: boolean;      // 是否开启进场动画
}>(), {
  isFullPage: true,
  animate: true,
  loading: false
});

const emit = defineEmits([
  'update:selectedFirst', 
  'update:selectedSecond', 
  'cell-click', 
  'search', 
  'sort'
])

// 动态获取图标组件
const PageIcon = computed(() => {
  const iconName = props.config.labels.icon || 'Database'
  return (Icons as any)[iconName] || Icons.Database
})

// 1. 自动监控快速筛选（级联选择器）
watch(
  [() => props.selectedFirst, () => props.selectedSecond], 
  ([val1, val2]) => {
        // 调试点：如果这里打印出 [[...]] 嵌套数组，说明 emitPath 设置没生效
    console.log('Selected Samples:', val1, val2); 
    if (val1?.length || val2?.length) {
      tracker.trackFilter(props.config.labels.title, { 
        [props.config.labels.filterFirst]: val1,
        [props.config.labels.filterSecond]: val2
      }, props.filteredData.length);
    }
  },
  { deep: true }
);

// 2. 自动监控表格内搜索
// 注意：searchForms 是响应式对象，直接监听
watch(
  () => ({ ...props.searchForms }),
  (newVal) => {
    const hasValue = Object.values(newVal).some(v => v !== '');
    if (hasValue) {
      tracker.trackFilter(`${props.config.labels.title}_TableSearch`, newVal, props.filteredData.length);
    }
  },
  { deep: true }
);
</script>
