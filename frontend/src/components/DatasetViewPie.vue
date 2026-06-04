<script setup lang="ts">
import { shallowRef, toRef, watch } from 'vue';
import { useECharts } from '@/hooks/useECharts';
import { useChartLinkage } from '@/hooks/useChartLinkage';
import { useDebounceFn } from '@vueuse/core';
import { tracker } from '@/utils/tracker';

const props = defineProps<{
  series_pie: any[];
  series_stack: any[];
  top: number;
}>();

// 1. 转换 Props 为响应式 Ref
const pieData = toRef(props, 'series_pie');
const stackData = toRef(props, 'series_stack');

// 1. 定义两个图表
const { chartRef: pieRef, chartInstance: pieInst } = useECharts(pieData, (val) => ({
  /* 饼图配置 */
  title: { 
    text: `Top ${props.top} tRNA Abundance`, 
    left: 'center', top: '5%',
    textStyle: { fontSize: 16, color: '#0f172a', fontWeight: 'bold' } 
  },
  tooltip: { trigger: 'item', backgroundColor: 'rgba(255, 255, 255, 0.9)', borderWidth: 0 },
  legend: { orient: 'vertical', left: '5%', top: 'middle', type: 'scroll' },
  series: [{
    name: 'tRNA', type: 'pie', radius: ['40%', '70%'], center: ['60%', '55%'],
    data: val, // 💡 直接用传进来的参数
    itemStyle: { borderRadius: 4, borderColor: '#fff', borderWidth: 2 },
    label: { show: false }
  }]
}));

const { chartRef: stackRef, chartInstance: stackInst } = useECharts(stackData, (val) => ({
  /* 堆叠图配置 */
  // ... 堆叠图配置 ...
  title: { 
    text: 'Coverage Landscape', left: 'center', top: '5%',
    textStyle: { fontSize: 16, color: '#0f172a', fontWeight: 'bold' } 
  },
  legend: { show: false },
  tooltip: { trigger: 'axis', backgroundColor: 'rgba(255, 255, 255, 0.9)' },
  grid: { top: '20%', left: '8%', right: '5%', bottom: '15%', containLabel: true },
  xAxis: { type: 'category', boundaryGap: false, data: Array.from({ length: 100 }, (_, i) => i + 1) },
  yAxis: { type: 'value', splitLine: { lineStyle: { type: 'dashed' } } },
  series: val.map((s: any) => ({
    ...s,
    emphasis: { focus: 'series' }
  }))
}));


// 💡 建立一个临时的引用来存放堆叠图实例，用于联动
// const stackInst = shallowRef<any>(null);

// 2. 托管堆叠图 (先初始化，拿到实例)
// const { chartRef: stackRef } = useECharts(stackData, (val) => ({
//   // ... 堆叠图配置 ...
//   title: { 
//     text: 'Coverage Landscape', left: 'center', top: '5%',
//     textStyle: { fontSize: 16, color: '#0f172a', fontWeight: 'bold' } 
//   },
//   legend: { show: false },
//   tooltip: { trigger: 'axis', backgroundColor: 'rgba(255, 255, 255, 0.9)' },
//   grid: { top: '20%', left: '8%', right: '5%', bottom: '15%', containLabel: true },
//   xAxis: { type: 'category', boundaryGap: false, data: Array.from({ length: 100 }, (_, i) => i + 1) },
//   yAxis: { type: 'value', splitLine: { lineStyle: { type: 'dashed' } } },
//   series: val.map((s: any) => ({
//     ...s,
//     emphasis: { focus: 'series' }
//   }))
// }), (instance) => {
//   stackInst.value = instance; // 拿到实例存起来
// });

// // 3. 托管饼图 (并在渲染后直接绑定联动)
// const { chartRef: pieRef } = useECharts(pieData, (val) => ({
//   // ... 饼图配置 ...
//   title: { 
//     text: `Top ${props.top} tRNA Abundance`, 
//     left: 'center', top: '5%',
//     textStyle: { fontSize: 16, color: '#0f172a', fontWeight: 'bold' } 
//   },
//   tooltip: { trigger: 'item', backgroundColor: 'rgba(255, 255, 255, 0.9)', borderWidth: 0 },
//   legend: { orient: 'vertical', left: '5%', top: 'middle', type: 'scroll' },
//   series: [{
//     name: 'tRNA', type: 'pie', radius: ['40%', '70%'], center: ['60%', '55%'],
//     data: val, // 💡 直接用传进来的参数
//     itemStyle: { borderRadius: 4, borderColor: '#fff', borderWidth: 2 },
//     label: { show: false }
//   }]
// }), (pieInst) => {
//   // 💡 联动逻辑直接写在回调里，不需要 watch 监听实例
//   if (!stackInst.value) return;
  
//   pieInst.off('mouseover');
//   pieInst.on('mouseover', (params: any) => {
//     if (params.name !== 'Others') {
//       stackInst.value.dispatchAction({ type: 'legendInverseSelect' });
//       stackInst.value.dispatchAction({ type: 'legendSelect', name: params.name });
//     }
//   });
//   pieInst.on('mouseout', () => stackInst.value.dispatchAction({ type: 'legendAllSelect' }));
// });


// 2. 一行代码解决联动（不再需要 watch 和 onmouseover）
useChartLinkage(pieInst, stackInst, (p, s) => {
  p.off('mouseover'); // 防重复绑定
  p.on('mouseover', (params: any) => {
    if (params.name !== 'Others') {
      s.dispatchAction({ type: 'legendInverseSelect' });
      s.dispatchAction({ type: 'legendSelect', name: params.name });
            // 触发业务埋点
      debouncedTrack(params.name);
    }

  });
  p.on('mouseout', () => s.dispatchAction({ type: 'legendAllSelect' }));
});
const debouncedTrack = useDebounceFn((tRNA) => {
  tracker.trackEvent('chart_tRNA_focus', { 
    tRNA_name: tRNA,
    action: 'hover_linkage' 
  });
}, 800); // 💡 用户停留 800ms 才算有效关注

</script>

<template>
  <div class="grid grid-cols-1 xl:grid-cols-2 gap-8 w-full min-h-[500px]">
    <!-- 餅圖容器 -->
    <div class="bg-white rounded-xl border border-slate-100 p-4 shadow-sm">
      <div ref="pieRef" class="w-full h-[450px]"></div>
    </div>
    <!-- 堆疊圖容器 -->
    <div class="bg-white rounded-xl border border-slate-100 p-4 shadow-sm">
      <div ref="stackRef" class="w-full h-[450px]"></div>
    </div>
  </div>
</template>


<!-- 为什么不建议记录所有的 Hover？数据爆炸：用户鼠标在图表上晃一圈可能产生几十条记录，后端日志会被瞬间塞满。低价值：知道用户鼠标经过了 A 碱基但不代表他真的关心 A，可能只是路过。2. 哪些“交互”最有记录价值？针对你现在的两个图表，以下两个动作最值得埋点：联动触发（高价值行为）：当用户 Hover 饼图导致堆叠图发生联动时。这说明用户在针对性地查看某个 tRNA 的分布。图表初次渲染（性能监控）：记录图表渲染花了多久。3. 如何在 Hooks 架构下优雅地实现？我们不需要 v-track，因为 ECharts 的内部交互必须通过 ECharts Event 来抓取。我们直接把埋点写在组件的联动逻辑里： -->