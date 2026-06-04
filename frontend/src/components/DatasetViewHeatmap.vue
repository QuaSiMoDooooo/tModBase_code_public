<script setup lang="ts">
import { toRef } from 'vue';
import { useECharts } from '@/hooks/useECharts';

interface Props {
  heatmapData: { xLabels: number[]; yLabels: string[]; points: any[] };
  referenceData?: any;
  loading?: boolean;
  base?: string;
  gap?: boolean;
}
const props = withDefaults(defineProps<Props>(), { loading: false, base: 'Overall', gap: true });
const emit = defineEmits(['update:base', 'update:gap']);

// 💡 解决问题 4 & 5：动态按钮样式，完全基于你的 style.css 变量
const getBtnClass = (base: string) => {
  const baseStyle = 'h-8 min-w-[75px] px-4 text-[11px] font-black rounded-md transition-all duration-300 flex items-center justify-center tracking-tighter';
  
  if (props.base !== base) return `${baseStyle} text-muted-foreground hover:text-foreground hover:bg-muted`;
  
  // 💡 核心：Overall 动态跟随主题色 --primary
  if (base === 'Overall') return `${baseStyle} bg-primary text-white shadow-lg shadow-primary/20`;

  // 生物学特定碱基颜色（这些通常保持科研约定，但也可以映射到 chart-X 变量）
  const colorMap: Record<string, string> = {
    'A': 'bg-[#5DAA68] text-white', // A 常用绿色
    'C': 'bg-[#6688CC] text-white', // C 常用蓝色
    'G': 'bg-[#F4DB7D] text-slate-800', // G 常用黄色
    'T': 'bg-[#FF6A3D] text-white'  // T 常用橙色
  };
  return `${baseStyle} ${colorMap[base]} shadow-md`;
};

// 🚀 使用 Hook 托管
const heatmapSource = toRef(props, 'heatmapData');
const { chartRef } = useECharts(heatmapSource, (data) => {
  const hasRef = !!props.referenceData;
  const rawRef = props.referenceData || {};

  return {
    // 💡 解决问题 1：增加 top 边距，防止标题重叠
    grid: [
      { height: hasRef ? '52%' : '82%', top: hasRef ? '36%' : '10%', right: '4%', width: '92%', left: '4%', containLabel: true },
      { height: '18%', top: '8%', right: '4%', width: '92%', left: '4%', show: hasRef }
    ],
    title: [
      { 
        text: 'Mismatch Landscape', left: 'center', top: hasRef ? '30%' : '2%',
        textStyle: { fontSize: 16, color: 'hsl(var(--foreground))', fontWeight: 'bold' } 
      },
      { 
        text: hasRef ? 'Known Modification Reference' : '', left: 'center', top: '0.5%',
        textStyle: { fontSize: 18, color: 'hsl(var(--foreground))', fontWeight: 'bold' } 
      }
    ],
    // 2. 💡 修正 xAxis：映射到两个 grid
    xAxis: [
      { 
        type: 'category', 
        data: data.xLabels || [], 
        gridIndex: 0, // 对应热图
        axisLabel: { interval: 4, fontSize: 9, color: '#94a3b8' },
        axisLine: { lineStyle: { color: '#e2e8f0' } },
        axisTick: { alignWithLabel: true }
      },
      { 
        type: 'category', 
        data: data.xLabels || [], 
        gridIndex: 1, // 对应顶部柱状图
        show: false   // 隐藏轴线，节省空间
      }
    ],
    // 3. 💡 修正 yAxis：一个分类轴（热图），一个数值轴（柱状图）
    yAxis: [
      { 
        type: 'category', 
        data: data.yLabels || [], 
        gridIndex: 0, 
        show: false // 根据你的要求，隐藏 tRNA 名称以保持紧凑
      },
      { 
        type: 'value', 
        max: 1, 
        gridIndex: 1, 
        show: hasRef, // 只有有参考数据时才显示左侧数值刻度
        axisLabel: { fontSize: 9, color: '#94a3b8' },
        splitLine: { lineStyle: { type: 'dashed', color: '#f1f5f9' } }
      }
    ],
    tooltip: {
      show: true,
      trigger: 'item',
      // 💡 确保背景和边框符合 Shadcn 风格
      backgroundColor: 'rgba(255, 255, 255, 0.98)',
      borderRadius: 8,
      padding: 12,
      borderWidth: 1,
      borderColor: '#e2e8f0', // border-slate-200
      shadowColor: 'rgba(0, 0, 0, 0.1)',
      shadowBlur: 10,
      textStyle: { color: '#1e293b' },
      
      // 💡 核心逻辑：在这里进行精确定位
      formatter: (params: any) => {
        // 1. 处理顶部柱状图
        if (params.componentSubType === 'bar') {
          const val = typeof params.data === 'number' ? params.data.toFixed(3) : '0.000';
          return `
            <div style="font-size: 10px; color: #64748b; font-weight: 900; text-transform: uppercase; margin-bottom: 4px;">Known Mod</div>
            <div style="display: flex; justify-content: space-between; gap: 16px; align-items: center;">
              <span style="font-weight: 500;">Position ${params.dataIndex + 1}:</span>
              <span style="font-family: monospace; font-weight: 900; color: #10b981;">${val}</span>
            </div>
          `;
        }

        // 2. 💡 核心修复：处理热图小格子
        if (params.componentSubType === 'heatmap' && params.data) {
          const [xIdx, yIdx, val] = params.data;
          
          // 💡 关键：通过 yIdx 从 data.yLabels 里找全名
          const tRNA_Name = data.yLabels && data.yLabels[yIdx] ? data.yLabels[yIdx] : 'Unknown tRNA';
          // 💡 关键：通过 xIdx 从 data.xLabels 里找实际位点
          const pos = data.xLabels && data.xLabels[xIdx] ? data.xLabels[xIdx] : (xIdx + 1);

          // 构造美化后的 HTML
          return `
            <div style="min-width: 160px;">
              <div style="border-bottom: 1px solid #f1f5f9; padding-bottom: 6px; margin-bottom: 6px;">
                <div style="font-size: 10px; color: #5DAA68; font-weight: 900; text-transform: uppercase; letter-spacing: 0.05em;">tRNA Entity</div>
                <div style="font-weight: 900; color: #0f172a; font-size: 13px;">${tRNA_Name}</div>
              </div>
              <div style="display: flex; justify-content: space-between; font-size: 11px; margin-bottom: 4px;">
                <span style="color: #64748b;">Position:</span>
                <span style="font-family: monospace; font-weight: 700; color: #3b82f6;">P:${pos}</span>
              </div>
              <div style="display: flex; justify-content: space-between; font-size: 11px;">
                <span style="color: #64748b;">Mismatch:</span>
                <span style="font-weight: 700; color: #0f172a;">${(val * 100).toFixed(2)}%</span>
              </div>
            </div>
          `;
        }
        return '';
      }
    },

    visualMap: [{
      min: 0, max: 1, calculable: true, orient: "horizontal", left: "center", bottom: '1%',
      // 💡 视觉映射：高值颜色自动跟随主题 primary
      inRange: { color: ['#e2e8f0', '#94a3b8', '#f59e0b', '#ef4444', '#7f1d1d'] } 
    }],
    series: [
      { 
        name: 'heatmap', type: 'heatmap', 
        xAxisIndex: 0, yAxisIndex: 0, // 💡 必须明确绑定坐标轴索引
        data: data.points || [], 
        progressive: 4000, animation: false,
        itemStyle: { borderWidth: props.gap ? 0.3 : 0, borderColor: 'white' }
      },
      // 💡 柱状图 A 直接对齐主题 primary 变量
      { name: 'A', type: 'bar', stack: 'ref', xAxisIndex: 1, yAxisIndex: 1, data: rawRef.A || [], color: '#5DAA68' },
      { name: 'C', type: 'bar', stack: 'ref', xAxisIndex: 1, yAxisIndex: 1, data: rawRef.C || [], color: '#6688CC' },
      { name: 'G', type: 'bar', stack: 'ref', xAxisIndex: 1, yAxisIndex: 1, data: rawRef.G || [], color: '#F4DB7D' },
      { name: 'U', type: 'bar', stack: 'ref', xAxisIndex: 1, yAxisIndex: 1, data: rawRef.T || [], color: '#FF6A3D' }
    ]
  };
});
</script>

<template>
  <div class="flex flex-col w-full relative bg-background rounded-xl border border-border shadow-sm p-5">
    <!-- 💡 控制栏：完全使用 Tailwind 主题类 -->
    <div class="flex items-center justify-between mb-8 px-2">
      <div class="flex items-center gap-10">
        <!-- Base Filter -->
        <div class="flex items-center gap-4">
          <span class="text-[10px] font-black text-muted-foreground uppercase tracking-widest">Base Filter</span>
          <div class="inline-flex p-1 bg-muted/50 rounded-lg border border-border gap-1">
            <button v-for="b in ['Overall', 'A', 'C', 'G', 'T']" :key="b"
              v-track="{ event: 'base_filter_change', base: b, dataset: $route.query.dataset }"
              @click="$emit('update:base', b)" 
              :class="getBtnClass(b)"
            >
              {{ b }}
            </button>
          </div>
        </div>

        <!-- 💡 解决问题 3：Switch UI 采用 Primary 主色 -->
        <div class="flex items-center gap-4">
          <span class="text-[10px] font-black text-muted-foreground uppercase tracking-widest">Grid Line</span>
          <button 
            v-track="{ event: 'grid_toggle', current_status: gap }"
            @click="$emit('update:gap', !gap)" 
            class="flex items-center gap-3 px-4 py-1.5 bg-background border border-border rounded-full hover:border-primary/50 transition-all shadow-sm"
        >
            <span :class="['text-[9px] font-bold uppercase', !gap ? 'text-primary' : 'text-muted-foreground']">No Gap</span>
            <div :class="['w-8 h-4 rounded-full relative transition-colors duration-300', gap ? 'bg-primary' : 'bg-muted']">
              <div :class="['absolute top-0.5 w-3 h-3 bg-white rounded-full shadow-sm transition-transform duration-300', gap ? 'left-4.5' : 'left-0.5']"></div>
            </div>
            <span :class="['text-[9px] font-bold uppercase', gap ? 'text-primary' : 'text-muted-foreground']">Standard</span>
          </button>
        </div>
      </div>
    </div>

    <!-- 💡 解决问题 2：固定高度使方块更精致 -->
    <div ref="chartRef" class="w-full h-[460px]"></div>

    <!-- Loading Overlay -->
    <div v-if="loading" class="absolute inset-0 flex items-center justify-center bg-background/60 backdrop-blur-[2px] z-50 rounded-xl">
      <div class="flex flex-col items-center gap-3">
        <div class="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
        <p class="text-[11px] font-bold text-muted-foreground animate-pulse tracking-widest">LOADING MISMATCH...</p>
      </div>
    </div>
  </div>
</template>


<!-- 满血版”增强点说明：零性能损耗：指令直接在原生 DOM 上监听，不经过 Vue 的响应式层层派发。TraceID 闭环：它会自动读取 services/config.ts 里生成的 FE_XXXX ID。这意味着当你点击按钮导致接口报错时，按钮点击记录和接口错误记录拥有同一个 ID，你能瞬间还原用户操作路径。扩展性：如果你以后想增加“滑过（Hover）”埋点，只需要在指令里增加 mouseenter 监听即可。 -->