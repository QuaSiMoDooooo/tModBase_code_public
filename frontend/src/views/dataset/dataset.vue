<template>
  <div class="flex flex-col gap-6 p-2 md:p-6 bg-background animate-in fade-in duration-500">
    <!-- 顶部标题 -->
    <!-- 已经封装进了DataTableMaster -->
    <!-- 组合组件：一站式解决 筛选 + 导出 + 表格 -->
    <DataTableMaster 
      :config="DATASET_PAGE_CONFIG"
      v-model:selectedFirst="selectedSample"
      v-model:selectedSecond="selectedTechnology"

      :tableData="tableData"
      :filteredData="filteredList"

      :searchForms="searchForms"
      :loading="loading"

      @cell-click="handleCellClick"
      @sort="handleSort"
    />

  </div>

</template>

<script setup lang="ts">
import type { DatasetRecord } from '@/types/dataset';
import { computed, reactive, onMounted} from 'vue';
import { useRouter } from 'vue-router';
import { storeToRefs } from 'pinia';
import { refDebounced } from '@vueuse/core';
import { useDatasetStore } from '@/stores/datasetStore';

import { DATASET_COLUMNS, DATASET_PAGE_CONFIG } from './config';
import { tracker } from '@/utils/tracker';
import DataTableMaster from '@/components/common/DataTableMaster.vue'

const router = useRouter();
const store = useDatasetStore();
const { tableData, loading, selectedSample, selectedTechnology } = storeToRefs(store);

// --- 1. 搜索表单状态 ---
const searchForms = reactive<Record<string, string>>({});
// 确保所有字段初始化为空字符串，且不要有 undefined
DATASET_PAGE_CONFIG.columns.forEach(col => { 
  searchForms[col.field] = ''; 
});
DATASET_COLUMNS.forEach(col => { searchForms[col.field] = ''; });

// 防抖处理
const debouncedSearch = refDebounced(computed(() => ({ ...searchForms })), 350);
// 关键修复点：显式告诉 TS 这是字符串数组
const debouncedSample = refDebounced<string[]>(selectedSample, 350);
const debouncedTech = refDebounced<string[]>(selectedTechnology, 350);


// src/views/dataset/dataset.vue

const filteredList = computed(() => {
  // 调试日志：如果数据清零，请看控制台这两个数组的内容是否对调了
  // console.log('🔍 当前样本筛选:', debouncedSample.value);
  // console.log('🔍 当前技术筛选:', debouncedTech.value);
  // 如果 tableData 还没加载回来，直接返回空
  if (!tableData.value || tableData.value.length === 0) return [];
  
  return tableData.value.filter((row: DatasetRecord) => {
    
    // 1. 样本/物种匹配 (改为 some + includes 模糊匹配)
    // 逻辑：只要选中的任何一个标签被 Species 或 Sample 包含，就通过
    const sampleMatch = debouncedSample.value.length === 0 || 
      debouncedSample.value.some(tag => {
        const t = String(tag).toLowerCase();
        return (row.Species?.toLowerCase().includes(t)) || 
               (row.Sample?.toLowerCase().includes(t));
      });

    // 2. 技术匹配
    const techMatch = debouncedTech.value.length === 0 || 
      debouncedTech.value.some(tag => {
        const t = String(tag).toLowerCase();
        return (row.Technology?.toLowerCase().includes(t)) || 
               (row.TechnologyClass?.toLowerCase().includes(t));
      });

    // 3. 表格内搜索 (保持原样，增加安全判断)
    const tableSearchMatch = Object.keys(debouncedSearch.value).every(field => {
      const searchVal = String(debouncedSearch.value[field] || '').toLowerCase().trim();
      if (!searchVal) return true;
      const cellVal = String((row as any)[field] || '').toLowerCase();
      return cellVal.includes(searchVal);
    });

    return sampleMatch && techMatch && tableSearchMatch;
  });
});



// --- 3. 事件处理 ---
const handleCellClick = ({ row }: any) => {
  const datasetId = row.Dataset;
  if (datasetId && datasetId !== '-') {
    // 💡 记录点击留存：用户通过筛选 A 找到了 数据 B
    tracker.trackNavigation(
      'DatasetList', 
      'DatasetView', 
      datasetId, 
      { species: row.Species, technology: row.Technology }
    );

    router.push({ path: '/dataset-view', query: { dataset: datasetId } });
  }
};

// src/views/dataset/dataset.vue

const handleSort = (col: any) => {
  // 1. 获取当前点击列的 field 和当前 order
  const field = col.field;
  const currentOrder = col.order || '';
  let nextOrder: 'asc' | 'desc' | '' = '';

  // 2. 逻辑：空 -> asc -> desc -> 空 (1:1 还原你老代码的排序轮转)
  if (currentOrder === '') nextOrder = 'asc';
  else if (currentOrder === 'asc') nextOrder = 'desc';
  else nextOrder = '';

  // 3. 核心修复：更新 DATASET_COLUMNS 中对应列的状态，触发 UI 变色
  DATASET_COLUMNS.forEach(c => {
    if (c.field === field) {
      c.order = nextOrder; // 点亮当前列
    } else {
      c.order = ''; // 清空其他列的排序状态（保证只有一列被激活）
    }
  });

  // 4. [埋点切入点]：记录用户排序行为，用于后期分析数据热度
  tracker.trackEvent('table_sort', { 
    field, 
    order: nextOrder,
    page: 'DatasetList' 
  });

  // 5. 执行真实的数据排序逻辑 (调用之前写好的 tableData.sort)
  if (nextOrder === '') {
     // 如果取消排序，可以调用 store.fetchList() 恢复原始数据顺序
  } else {
    tableData.value.sort((a, b) => {
      const valA = String((a as any)[field] || '');
      const valB = String((b as any)[field] || '');
      return nextOrder === 'asc' 
        ? valA.localeCompare(valB, 'zh-Hans-CN', { numeric: true })
        : valB.localeCompare(valA, 'zh-Hans-CN', { numeric: true });
    });
  }
};


onMounted(() => {
  store.fetchList();
});
</script>

<style scoped>
/* Dataset 页面特有的微调 */
:deep(.vxe-table--bio) {
  /* 确保表格高度占满或符合你的 650px 设计 */
  min-height: 650px;
}
</style>
