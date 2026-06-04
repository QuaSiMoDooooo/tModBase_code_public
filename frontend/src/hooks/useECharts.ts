// src/hooks/useECharts.ts
import { ref, shallowRef, watch, onMounted, onBeforeUnmount, nextTick } from 'vue';
import type { Ref } from 'vue';
import * as echarts from 'echarts';
import { useResizeObserver } from '@vueuse/core';
import { tracker } from '@/utils/tracker';

export function useECharts(
  dataRef: Ref<any>, // 响应式数据源
  optionsFn: (data: any) => echarts.EChartsOption, // 配置生成函数
  // 💡 新增：渲染完成后的回调，把实例传出去
  onRendered?: (instance: echarts.ECharts) => void 
) {
  const chartRef = ref<HTMLElement | null>(null);
  const chartInstance = shallowRef<echarts.ECharts | null>(null);

  const render = async () => {
    const startTime = Date.now(); // 💡 记录开始时间
    await nextTick();
    // 💡 渲染卫兵：没 DOM 或没宽度（Tab 隐藏）不强行渲染，防止红字
    if (!chartRef.value || chartRef.value.clientWidth === 0) return;
    
    if (!chartInstance.value) {
      chartInstance.value = echarts.init(chartRef.value);
    }

    chartInstance.value.setOption(optionsFn(dataRef.value), true);

  // 💡 自动记录渲染性能
    const duration = Date.now() - startTime;
    tracker.trackEvent('chart_render_perf', {
        duration: `${duration}ms`,
        chart_id: chartRef.value.id || 'anonymous_chart'
    });

    // 💡 渲染完后，自动执行你传入的联动逻辑
    if (onRendered) onRendered(chartInstance.value);
  };

  // 💡 修正 2：核心！监听容器尺寸变化
  // 当 Tab 切换回来，宽度从 0 变正数时，它会立刻触发 resize
  useResizeObserver(chartRef, (entries) => {
    const entry = entries[0];
    const { width, height } = entry.contentRect;
    
    if (width > 0 && height > 0) {
      if (!chartInstance.value) {
        // 如果之前因为隐藏没初始化，现在补上
        render();
      } else {
        // 如果已经有了，执行缩放
        chartInstance.value.resize();
      }
    }
  });

  // 1. 自动监听：数据变了自己画
  watch(dataRef, () => render(), { deep: true });

  onMounted(() => render());

  onBeforeUnmount(() => {
    if (chartInstance.value) {
        chartInstance.value.dispose();
        chartInstance.value = null; // 💡 显式置空，释放内存
    }
  });

  return { chartRef, chartInstance };
}

