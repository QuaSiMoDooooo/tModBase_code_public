// src/hooks/useVXETable.ts
import { tracker } from '@/utils/tracker';
import { ref, watch, nextTick, onMounted, onUnmounted } from 'vue';
import type { Ref } from 'vue';

/**
 * 💡 彻底消灭黄线：我们不再显式从库里导组件，只导类型
 * 如果以后要用 VxeUI 的方法，可以在这里按需 import type
 */
export type VxeGridProps = any; 

export interface VxeTableGridInstance<T = any> {
  $el: HTMLElement;
  loadData: (data: T[]) => Promise<any>;
  reloadData: (data: T[]) => Promise<any>;
  recalculate: () => Promise<any>;
}

/**
 * 满血版 VXE-Table 托管 Hook
 * 功能：高性能 loadData 引擎 + 自动校准尺寸 + 零响应式损耗
 */
export function useVXETable<T = any>(
  dataRef: Ref<T[]>,
  configFn: (data: T[]) => VxeGridProps
) {
  const xGrid = ref<VxeTableGridInstance<T>>();

  // 1. 核心：绕过 Vue Proxy 的高性能加载
  const loadData = async () => {
    const startTime = Date.now(); // 💡 记录渲染开始时间
    await nextTick();
    const $grid = xGrid.value;
    if ($grid && dataRef.value) {
        try {
            await $grid.loadData(dataRef.value); // 💡 这里是满血性能的关键
            await $grid.recalculate(); // 💡 解决 Tab 切换白屏
                // 💡 自动化埋点：记录表格加载性能
            const duration = Date.now() - startTime;
            tracker.trackEvent('table_render_perf', {
                row_count: dataRef.value.length,
                duration: `${duration}ms`,
                // 尝试获取容器ID，方便区分是哪个表格
                table_id: $grid.$el?.id || 'anonymous_table'
            });
        } catch (err) {
            tracker.trackEvent('table_render_error', { error: String(err) });
        }
    }
  };

  // 2. 深度监听数据源变化
  watch(() => dataRef.value, () => loadData(), { deep: true });

  // 3. 自动感应容器大小 (核心：解决切回 Tab 导致表格缩小的 Bug)
  let resizeObserver: ResizeObserver | null = null;
  
  onMounted(() => {
    loadData();
    if (xGrid.value?.$el) {
      resizeObserver = new ResizeObserver(() => {
        xGrid.value?.recalculate();
      });
      resizeObserver.observe(xGrid.value.$el);
    }
  });

  onUnmounted(() => {
    resizeObserver?.disconnect();
    xGrid.value = undefined;
  });

  return {
    xGrid,
    loadData,
    gridOptions: configFn(dataRef.value)
  };
}
