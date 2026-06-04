<script setup lang="ts">
import { toRef, computed, shallowRef } from 'vue';
import { useTRNATableState } from '@/hooks/useTRNATableState';
import { Slider } from '@/components/ui/slider';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Progress } from '@/components/ui/progress';
import SequenceCanvasCell from './SequenceCanvasCell.vue';
import { ElPopover } from 'element-plus';
import 'element-plus/es/components/popover/style/css';
import { useRouter, useRoute } from 'vue-router';
import { tracker } from '@/utils/tracker';


const router = useRouter();
const route = useRoute();

const props = defineProps<{ rows: any[]; structure?: string; stemLoop?: string; }>();

const { thresholdArr, signalMode, filterName, dynamicHeight, isVisible, hoverItem, processedData } = useTRNATableState(toRef(props, 'rows'));

const virtualAnchor = shallowRef<any>(null);

// 💡 解决 handleBaseHover 数据不更新的问题
const handleBaseHover = (item: any, anchor: any) => {
  if (!item || !anchor) { isVisible.value = false; return; }
  // 💡 强制解构，确保弹窗内数据实时反映 Mismatch/Stop 数值
  hoverItem.value = { ...item }; 
  virtualAnchor.value = anchor;
  isVisible.value = true;
};

const headerBaseStyle = "font-family: 'Courier New', monospace; font-size: 17px; letter-spacing: 0; white-space: pre; line-height: 1.2; padding-left: 8.5px;";

const headerStatic = {
  structure: `<div style="${headerBaseStyle}">.<span style="background-color: #FFCC99">(((((((</span>..<span style="background-color: #CCFFCC">((((</span>...........<span style="background-color: #CCFFCC">))))</span>.<span style="background-color:#66CCFF">(((((</span>.......<span style="background-color: #66CCFF">)))))</span>........................<span style="background-color: #FFCCCC">(((((</span>.......<span style="background-color:#FFCCCC">)))))</span><span style="background-color: #FFCC99">)))))))</span>.<span style="background-color:#ABFFFF">...</span></div>`,
  stem_loop: `<div style="${headerBaseStyle} margin-top: 4px;"> <span style="background-color: #FFCC99"> Acc-s </span>  <span style="background-color:#CCFFCC">D-s </span>  D-loop   <span style="background-color:#CCFFCC">D-s </span> <span style="background-color: #66CCFF">Ac-s </span>Ac-loop<span style="background-color: #66CCFF">Ac-s </span>    Variable-Region     <span style="background-color: #FFCCCC"> T-s </span>T-loop <span style="background-color:#FFCCCC"> T-s </span><span style="background-color: #FFCC99"> Acc-s </span> <span style="background-color: #ABFFFF">CCA</span></div>`
};

const gridOptions = computed(() => ({
  border: true, rowConfig: { isHover: true, height: 42 },
  scrollY: { enabled: true, gt: 0 },
  columns: [
    { field: 'name', width: 220, fixed: 'left' as const, slots: { header: 'name_header', default: 'name_default' } },
    { field: 'sequence', minWidth: 1100, slots: { header: 'sequence_header', default: 'sequence_default' } }
  ]
}));

const baseColors = { A: '#5DAA68', C: '#6688CC', G: '#F4DB7D', T: '#FF6A3D' };

/**
 * 格式化修饰名称：上下标转化及特殊符号替换
 */
const formatModText = (text: any) => {
    if (!text) return '';
    
    const f = ($1 : any) => {
        return $1.replace(",", "").replaceAll("p", "b");
    };
    
    let reg1 = new RegExp("[0-9]+", 'g');
    let reg2 = new RegExp(",<sup>[0-9]+</sup>", 'g');
    
    // 链式处理逻辑
    let result = text
        .replace(reg1, "<sup>$&</sup>")
        .replace(reg2, f)
        .replaceAll("Y", "Ψ")
        .replaceAll("tau", "τ");
        
    return result;
};

// 点击行跳转相关定义
const species_conversion: Record<string, string> = {
    'HSA':'Homo sapiens',
    'MMU':'Mus musculus',
    'SCE':'Saccharomyces cerevisiae',
}

const handleRowClick = ({ row }: { row: any }) => {
    // 1. 从当前 URL 获取 dataset 参数
    const datasetParam = (route.query.dataset as string) || '';
    if (!datasetParam) return;

    // 2. 解析物种 (例如 dataset_HSA -> HSA)
    const speciesKey = datasetParam.split('_')[1];
    const targetSpec = species_conversion[speciesKey] || 'Unknown';

    // 3. 埋点：记录用户对哪条 tRNA 感兴趣
    tracker.trackEvent('table_row_jump', {
        tRNA: row.name,
        dataset: datasetParam,
        species: targetSpec
    });

    // 4. 执行跳转
    router.push({
        path: "/trna-view",
        query: {
            name: row.name,
            spec: targetSpec,
            dataset: datasetParam
        }
    });
};

</script>

<template>
  <div class="space-y-4">
    <div class="p-6 bg-white border border-border rounded-xl shadow-sm grid grid-cols-1 lg:grid-cols-3 gap-8">
      <div class="lg:col-span-2 space-y-6">
        <div class="flex items-center gap-6">
          <Label class="w-24 text-[11px] font-black uppercase text-muted-foreground tracking-widest text-right">Signal Mode</Label>
          <RadioGroup v-model="signalMode" class="flex gap-4">
            <div class="flex items-center space-x-2 bg-slate-50 px-3 py-1.5 rounded-md border border-slate-100">
              <RadioGroupItem value="misincorporation" id="m" /><Label for="m" class="text-xs font-bold cursor-pointer">Mismatch</Label>
            </div>
            <div class="flex items-center space-x-2 bg-slate-50 px-3 py-1.5 rounded-md border border-slate-100">
              <RadioGroupItem value="stop" id="s" /><Label for="s" class="text-xs font-bold cursor-pointer">Stop Signal</Label>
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
      <div class="border-l pl-8 space-y-2 hidden lg:block text-xs">
        <p class="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-1">Visual Legend</p>
        <div class="flex items-center gap-2"><span class="w-3 h-3 rounded-sm bg-[#182978]"></span> <span>High Signal (>{{thresholdArr[0]}}%)</span></div>
        <div class="flex items-center gap-2"><span class="w-3 h-3 rounded-sm bg-[#F4DB7D] border"></span> <span>Known Modification</span></div>
        <div class="flex items-center gap-2"><span class="w-3 h-3 rounded-sm bg-[#FF6A3D]"></span> <span>High Signal & Mod</span></div>
      </div>
    </div>

    <div class="flex-1 relative border border-border rounded-xl bg-white overflow-hidden shadow-md">
      <vxe-grid 
        v-bind="gridOptions" 
        :data="processedData" 
        :height="dynamicHeight" 
        class="tRNA-structural-table clickable-rows"
        @cell-click="handleRowClick"
      >
        <template #name_header>
            <div class="px-3 pb-3 h-full flex flex-col justify-end border-r bg-slate-50/50">
              <div class="text-[12px] font-bold text-slate-500 tracking-wider mb-2">tRNA Name</div>
              <Input v-model="filterName" placeholder="Filter..." class="h-8 text-[11px] bg-white" />
            </div>
        </template>
        <template #name_default="{ row }"><span class="tRNA-name-cell-text">{{ row.name }}</span></template>
        <template #sequence_header>
            <div class="py-4 select-none bg-slate-50/30">
              <div class="text-[12px] font-black text-slate-400 mb-2 px-1 tracking-widest">Structure & Domains</div>
              <div v-html="headerStatic.structure"></div>
              <div v-html="headerStatic.stem_loop"></div>
            </div>
        </template>
        <template #sequence_default="{ row }">
             <SequenceCanvasCell :data="row.processedSequence" @base-hover="handleBaseHover" />
        </template>
      </vxe-grid>
    </div>

    <el-popover :visible="isVisible" :virtual-ref="virtualAnchor" virtual-triggering placement="top" :show-after="0" :hide-after="0" width="280" popper-style="padding: 0; border-radius: 12px; overflow: hidden; box-shadow: 0 20px 25px -5px rgb(0 0 0 / 0.1);">
        <div v-if="hoverItem" class="font-sans text-[13px]">
            <!-- 💡 问题 2 修复：动态标题逻辑，完全还原老代码 -->
            <div class="px-4 py-2 border-b bg-white">
                <span class="font-bold text-slate-700 text-sm">
                    <template v-if="hoverItem.status === 'high-mis-mod'">
                        {{ signalMode === 'mismatch' ? 'Mismatch' : 'Stop Signal' }} & Modification
                    </template>
                    <template v-else-if="hoverItem.status === 'high-mis'">
                        {{ signalMode === 'mismatch' ? 'Mismatch Analysis' : 'Stop Signal Analysis' }}
                    </template>
                    <template v-else-if="hoverItem.status === 'mod'">
                        Modification Detail
                    </template>
                    <template v-else>Detail</template>
                </span>
            </div>

            <div class="p-4 space-y-4">
                <!-- 💡 问题 1 修复：还原 Mod 标签和修饰文本显示 -->
                <div v-if="hoverItem.mod" class="flex items-center gap-2">
                    <!-- 经典的橙色 Mod 标签 -->
                    <span class="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-bold bg-orange-50 text-orange-500 border border-orange-100 uppercase tracking-tighter">
                        Mod
                    </span>
                    <!-- 修饰文本渲染，通过 CSS 锁死 sup 样式 -->
                    <span class="text-slate-600 font-medium mod-text-render" v-html="formatModText(hoverItem.mod)"></span>
                </div>

                <!-- 信号强度展示 (A/C/G/T 或 Stop) -->
                <div class="space-y-3">
                    <template v-if="signalMode === 'mismatch'">
                        <div v-for="(baseName, bidx) in ['A', 'C', 'G', 'T']" :key="baseName" class="space-y-1">
                            <div class="flex justify-between text-[11px] text-slate-500">
                                <span class="font-bold">{{ baseName }}:</span>
                                <span class="font-mono">{{ ((hoverItem.mismatchRaw?.[bidx] || 0) * 100).toFixed(1) }}%</span>
                            </div>
                            <div class="h-1.5 w-full bg-slate-100 rounded-full overflow-hidden">
                                <div class="h-full transition-all duration-500" 
                                    :style="{ 
                                        width: (hoverItem.mismatchRaw?.[bidx] * 100) + '%', 
                                        backgroundColor: baseColors[baseName as keyof typeof baseColors] 
                                    }">
                                </div>
                            </div>
                        </div>
                    </template>
                    <template v-else>
                        <!-- Stop 模式逻辑保持 -->
                        <div class="space-y-1.5">
                            <div class="flex justify-between font-bold text-slate-500">
                                <span>Contribution:</span>
                                <span class="text-[#182978]">{{ (hoverItem.rate || 0).toFixed(2) }}%</span>
                            </div>
                            <div class="h-2 w-full bg-slate-100 rounded-full overflow-hidden">
                                <div class="h-full bg-[#182978]" :style="{ width: (hoverItem.rate || 0) + '%' }"></div>
                            </div>
                            <div class="text-[10px] text-slate-400 text-right italic">Count: {{ hoverItem.stopCount }}</div>
                        </div>
                    </template>
                </div>
            </div>
        </div>
    </el-popover>
  </div>
</template>

<style scoped>

/* 💡 修正 1：tRNA Name 字体美化 */
.tRNA-name-cell-text {
    font-family: 'Inter', 'Segoe UI', Roboto, sans-serif; /* 使用现代无衬线字体 */
    font-weight: 700 !important;        /* 显著加粗 */
    font-size: 14px;        /* 增大字号 */
    color: #0f172a;         /* 深色更显专业 */
    padding-left: 12px;
    letter-spacing: -0.02em;
}

.tRNA-structural-table :deep(.vxe-header--column.field--sequence .vxe-cell) { 
    height: 100% !important;
    padding: 0 !important;
    display: flex !important;
    align-items: stretch !important; /* 让内部容器撑满高度 */
}
:deep(.crisp-canvas) { pointer-events: auto !important; cursor: crosshair !important; }
.tRNA-structural-table :deep(.vxe-body--column.field--sequence .vxe-cell) { padding: 0 !important; overflow: visible !important; }
.tRNA-structural-table :deep(.vxe-table--fixed-left-wrapper) { box-shadow: 10px 0 15px -10px rgba(0,0,0,0.1); border-right: 1px solid hsl(var(--border)); }
/* 💡 修正 3：表头背景与边框优化 */
.tRNA-structural-table :deep(.vxe-table--header-wrapper) {
    background-color: #f8fafc !important;
}

/* 让表格行高看起来更紧凑专业 */
.tRNA-structural-table :deep(.vxe-body--row) {
    cursor: pointer !important; /* 强制显示小手 */
    transition: background-color 0.2s ease;
}
/* 鼠标悬停在行上时，稍微加深背景色，增强反馈 */
.tRNA-structural-table :deep(.vxe-body--row.row--hover) {
    background-color: #f1f5f9 !important; /* 稍微深一点的浅灰色 */
}

/* 如果只想让 Name 列显示小手，可以更精确一点 */
.tRNA-structural-table :deep(.vxe-body--column.field--name) {
    text-decoration: none; /* 初始无下划线 */
}

.tRNA-structural-table :deep(.vxe-body--row:hover .field--name) {
    color: #182978; /* 悬浮时 Name 变色，引导点击 */
}

/* 💡 深度优化修饰文本：让上标更紧凑、位置更自然 */
:deep(.mod-text-render) {
    font-family: 'Inter', -apple-system, sans-serif;
    font-weight: 600;      /* 让 m 和 G 稍微加粗，更有质感 */
    color: #334155;
    line-height: 1;
    display: inline-flex;  /* 使用 flex 让字符水平对齐更稳 */
    align-items: baseline; /* 确保底部对齐 */
}

:deep(.mod-text-render sup) {
    font-size: 9px;            /* 稍微缩小字号，从 10px 降到 9px */
    font-weight: 700;          /* 上标加粗，防止变细模糊 */
    vertical-align: 0.4em;     /* 💡 核心：手动控制高度，不要用 super */
    line-height: 0;            /* 绝对锁死行高，防止撑开间距 */
    margin: 0 0.5px;           /* 极小的左右间距，让数字不粘连 */
    color: #1e293b;            /* 上标颜色加深 */
}

/* 移除可能存在的默认 margin */
:deep(.mod-text-render span) {
    margin: 0 !important;
    padding: 0 !important;
}
</style>
