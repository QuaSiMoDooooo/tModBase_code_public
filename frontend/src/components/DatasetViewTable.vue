<script setup lang="ts">
import { toRef } from 'vue';
import { useTRNATableState } from '@/hooks/useTRNATableState';
import { Popover, PopoverContent, PopoverAnchor } from '@/components/ui/popover';
import { Slider } from '@/components/ui/slider';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Progress } from '@/components/ui/progress'; // 💡 补一个 Shadcn 进度条
import SequenceCanvasCell from './SequenceCanvasCell.vue';

// 1. 属性定义
const props = defineProps<{
  rows: any[];
  structure?: string;
  stemLoop?: string;
}>();

// 2. 状态与逻辑托管 (100% 还原算法)
const {
  thresholdArr,
  signalMode,
  filterName,
  dynamicHeight,
  isVisible,
  hoverItem,
  virtualAnchor,
  processedData,
  openPopover
} = useTRNATableState(toRef(props, 'rows'));

// 3. 静态表头样式配置
const headerStatic = {
  structure: props.structure || `<div style="font-family: 'Courier New', monospace; font-weight: bold; line-height: 1.2; white-space: pre;">.<span style="background-color: #FFCC99">(((((((</span>..<span style="background-color: #CCFFCC">((((</span>...........<span style="background-color: #CCFFCC">))))</span>.<span style="background-color:#66CCFF">(((((</span>.......<span style="background-color: #66CCFF">)))))</span>........................<span style="background-color: #FFCCCC">(((((</span>.......<span style="background-color:#FFCCCC">)))))</span><span style="background-color: #FFCC99">)))))))</span>.<span style="background-color:#ABFFFF">...</span></div>`,
  stem_loop: props.stemLoop || `<div style="font-family: 'Courier New', monospace; white-space: pre; font-size: 14px; margin-top: 4px;"><span style="background-color: #FFCC99"> Acc-s </span> <span style="background-color:#CCFFCC">D-s </span> D-loop  <span style="background-color:#CCFFCC">D-s </span> <span style="background-color: #66CCFF">Ac-s </span>Ac-loop<span style="background-color: #66CCFF">Ac-s </span>    Variable-Region     <span style="background-color: #FFCCCC"> T-s </span>T-loop <span style="background-color:#FFCCCC"> T-s </span><span style="background-color: #FFCC99"> Acc-s </span> <span style="background-color: #ABFFFF">CCA</span></div>`
};

const baseColors = { A: '#5DAA68', C: '#6688CC', G: '#F4DB7D', T: '#FF6A3D' };

// 4. 辅助函数：格式化修饰名称 (100% 还原)
const formatModText = (text: string) => {
  if (!text) return '';
  return text.replace(/[0-9]+/g, "<sup>$&</sup>")
             .replace(/,<sup>[0-9]+<\/sup>/g, (m) => m.replace(",", "").replaceAll("p", "b"))
             .replaceAll("Y", "Ψ").replaceAll("tau", "τ");
};
</script>

<template>
  <div class="bio-table-root space-y-4 font-sans text-foreground">
    <!-- A. 控制面板 (Shadcn 风格) -->
    <div class="p-6 bg-white border border-border rounded-xl shadow-sm grid grid-cols-1 lg:grid-cols-3 gap-8">
      <div class="lg:col-span-2 space-y-6">
        <div class="flex items-center gap-6">
          <Label class="w-24 text-[11px] font-black uppercase text-muted-foreground tracking-widest text-right">Signal Mode</Label>
          <RadioGroup v-model="signalMode" class="flex gap-4">
            <div class="flex items-center space-x-2 bg-slate-50 px-3 py-1.5 rounded-md border border-slate-100">
              <RadioGroupItem value="mismatch" id="m" />
              <Label for="m" class="text-xs font-bold cursor-pointer">Mismatch Rate</Label>
            </div>
            <div class="flex items-center space-x-2 bg-slate-50 px-3 py-1.5 rounded-md border border-slate-100">
              <RadioGroupItem value="stop" id="s" />
              <Label for="s" class="text-xs font-bold cursor-pointer">Stop Signal</Label>
            </div>
          </RadioGroup>
        </div>
        
        <div class="flex items-center gap-6">
          <Label class="w-24 text-[11px] font-black uppercase text-muted-foreground text-right">Threshold</Label>
          <div class="flex-1 max-w-md flex items-center gap-4">
             <Slider v-model="thresholdArr" :max="100" :step="1" class="flex-1" />
             <span class="text-xs font-mono font-bold w-10 text-primary">{{ thresholdArr[0] }}%</span>
          </div>
        </div>
      </div>

      <!-- 图例区 -->
      <div class="border-l pl-8 space-y-3 hidden lg:block">
        <p class="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-2">Visual Legend</p>
        <div class="grid grid-cols-1 gap-2 text-xs">
          <div class="flex items-center gap-2"><span class="w-3 h-3 rounded-sm bg-[#182978]"></span> <span class="text-muted-foreground">High Signal (>{{thresholdArr[0]}}%)</span></div>
          <div class="flex items-center gap-2"><span class="w-3 h-3 rounded-sm bg-[#F4DB7D] border"></span> <span class="text-muted-foreground">Known Modification</span></div>
          <div class="flex items-center gap-2"><span class="w-3 h-3 rounded-sm bg-[#FF6A3D]"></span> <span class="text-muted-foreground">High Signal & Mod</span></div>
        </div>
      </div>
    </div>

    <!-- B. 高性能结构化表格 (Vxe-grid) -->
    <div class="border border-border rounded-xl bg-white overflow-hidden shadow-md">
      <vxe-grid
        :data="processedData"
        :height="dynamicHeight"
        :row-config="{ isHover: true, height: 42 }"
        :scroll-y="{ enabled: true, gt: 0 }"
        class="tRNA-structural-table"
      >
        <!-- Name 列 -->
        <vxe-column field="name" width="220" fixed="left">
          <template #header>
            <div class="px-3 py-2 space-y-2 bg-slate-50/50 h-full flex flex-col justify-center border-r">
              <div class="text-[11px] font-black uppercase text-slate-500 tracking-tighter">Entity Identity</div>
              <Input v-model="filterName" placeholder="Filter tRNA name..." class="h-8 text-[11px] bg-white" />
            </div>
          </template>
          <template #default="{ row }">
            <span class="font-mono font-black text-[13px] px-3 text-slate-900 drop-shadow-sm">{{ row.name }}</span>
          </template>
        </vxe-column>

        <!-- Sequence 核心渲染列 -->
        <vxe-column field="sequence">
          <template #header>
            <div class="py-4 select-none bg-slate-50/30">
              <div class="text-[10px] font-black uppercase text-slate-400 mb-2 px-3 tracking-widest">Structural Domains & Secondary Regions</div>
              <div class="px-3" v-html="headerStatic.structure"></div>
              <div class="px-3" v-html="headerStatic.stem_loop"></div>
            </div>
          </template>
          <template #default="{ row }">
             <SequenceCanvasCell 
                :data="row.processedSequence" 
                @base-hover="openPopover" 
             />
          </template>
        </vxe-column>
      </vxe-grid>
    </div>

    <!-- C. Shadcn 虚拟浮窗 (单例模式) -->
    <Popover :open="isVisible">
      <PopoverAnchor :virtual-ref="virtualAnchor" />
      <PopoverContent 
        class="w-64 p-0 shadow-2xl rounded-xl border-border overflow-hidden bg-white/95 backdrop-blur" 
        side="top" 
        :side-offset="8"
      >
        <div v-if="hoverItem">
          <!-- 标题栏 -->
          <div class="px-4 py-2 border-b bg-slate-50 flex justify-between items-center">
            <span class="text-2xl font-black font-mono text-slate-900">{{ hoverItem.base }}</span>
            <div class="text-right">
                <div class="text-[9px] font-black text-slate-400 uppercase leading-none">Position Index</div>
                <div class="text-xs font-bold text-primary font-mono">P:{{ hoverItem.idx + 1 }}</div>
            </div>
          </div>
          <!-- 详细信息 -->
          <div class="p-4 space-y-4">
             <div v-if="hoverItem.mod" class="space-y-1">
                <span class="text-[9px] font-black text-slate-400 uppercase tracking-widest">Known Modification</span>
                <div class="text-sm font-bold text-orange-600 bg-orange-50 px-2 py-1 rounded border border-orange-100 inline-block" 
                     v-html="formatModText(hoverItem.mod)"></div>
             </div>

             <div class="space-y-3">
                <span class="text-[9px] font-black text-slate-400 uppercase tracking-widest">Signal Distribution</span>
                <!-- 进度条逻辑 -->
                <template v-if="signalMode === 'stop'">
                    <div class="space-y-1">
                        <div class="flex justify-between text-[11px] font-bold">
                            <span>Contribution Rate</span>
                            <span class="text-[#182978] font-mono">{{ hoverItem.rate.toFixed(2) }}%</span>
                        </div>
                        <Progress :model-value="hoverItem.rate" class="h-2 bg-slate-100" />
                    </div>
                </template>
                <template v-else>
                    <div v-for="(base, bidx) in ['A', 'C', 'G', 'T']" :key="base" class="space-y-1">
                        <div class="flex justify-between text-[10px] font-bold">
                            <span class="opacity-70">{{ base }} Basis</span>
                            <span class="font-mono">{{ (hoverItem.mismatchRaw[bidx] * 100).toFixed(2) }}%</span>
                        </div>
                        <div class="h-1.5 w-full bg-slate-100 rounded-full overflow-hidden">
                            <div class="h-full transition-all" 
                                 :style="{ width: hoverItem.mismatchRaw[bidx] * 100 + '%', backgroundColor: baseColors[base as keyof typeof baseColors] }"></div>
                        </div>
                    </div>
                </template>
             </div>
          </div>
        </div>
      </PopoverContent>
    </Popover>
  </div>
</template>

<style scoped>
/* 核心布局修复：取消 vxe 默认限制，允许表头纵向撑开 */
.tRNA-structural-table :deep(.vxe-header--column.field--sequence .vxe-cell) {
    display: block !important;
    height: auto !important;
    padding: 0 !important;
}

/* 冻结列阴影增强：提升横向滚动的空间感 */
.tRNA-structural-table :deep(.vxe-table--fixed-left-wrapper) {
    box-shadow: 10px 0 15px -10px rgba(0,0,0,0.1);
    border-right: 1px solid hsl(var(--border));
}

/* 文字渲染优化 */
.font-mono {
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.02em;
}
</style>
