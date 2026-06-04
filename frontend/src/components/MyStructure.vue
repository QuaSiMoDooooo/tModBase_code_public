<!-- src/components/MyStructure.vue -->
<template>
  <div class="structure-render-root w-full h-full">
    <el-tabs v-model="activeTab" class="structure-tabs" @tab-change="refreshPlots">
      <el-tab-pane label="Secondary Structure" name="base">
        <div ref="baseContainer" class="rna-canvas"></div>
      </el-tab-pane>
      <el-tab-pane label="Modification Annotation" name="modified" :disabled="!hasModifiedData">
        <div ref="modifiedContainer" class="rna-canvas"></div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, nextTick } from 'vue';
import * as fornac from "@/fornac/fornac.js";

const props = defineProps<{
  data: any;
  hasModifiedData: boolean;
}>();

const activeTab = ref('base');
const baseContainer = ref<HTMLElement | null>(null);
const modifiedContainer = ref<HTMLElement | null>(null);

// 将修饰碱基（如 m1G）转换为带上标的 HTML/SVG 格式
const formatLabel = (label: any) => {
    if (label.length <= 1) return label;

    // 1. 特殊处理 m2,2G 这种情况 (两个数字上下堆叠)
    if (label.startsWith('m') && label.includes(',')) {
        const match = label.match(/^m([0-9]+),([0-9]+)([A-Z])$/);
        if (match) {
        const sup = match[1]; // 上标数字
        const sub = match[2]; // 下标数字
        const base = match[3]; // 碱基字母
        
          // dx="-0.45em" 是核心：在画完上标后，强制向左退回，再画下标
        return `
            <tspan font-size="0.8em" dx="-0.1em">m</tspan>
            <tspan font-size="0.55em" dy="-0.45em" dx="0.05em">${sup}</tspan>
            <tspan font-size="0.55em" dy="0.85em" dx="-0.55em">${sub}</tspan>
            <tspan font-size="0.9em" dy="-0.4em" dx="0.2em">${base}</tspan>
        `;
        }
    }

        // 处理普通修饰如 m1G (单数字上标)
    const simpleMatch = label.match(/^([a-z0-9,]+)([A-Z])$/);
    if (simpleMatch) {
        return `
            <tspan style="baseline-shift: super; font-size: 0.6em;">${simpleMatch[1]}</tspan>
            <tspan>${simpleMatch[2]}</tspan>
        `;
    }
    return label;
}

const drawPlot = async (containerDom: HTMLElement | null, options: any, fullParsedArray: string[] | null = null) => {
  if (!containerDom || !options.structure) return;
  containerDom.innerHTML = '';
  const container = new fornac.FornaContainer(containerDom, { 'animation': true, 'zoomable': true, 'editable': false });
  container.displayNumbering(false);
  container.addRNA(options.structure, options);
  container.setSize(600, 600);
  if (options.color) container.addCustomColorsText(options.color);

  if (fullParsedArray) {
    await nextTick();
    const textNodes = containerDom.querySelectorAll('text.fornac-nodeLabel');
    textNodes.forEach((node: any, index) => {
      const originalLabel = fullParsedArray[index];
      const circle = node.parentElement?.querySelector('circle');
      if (originalLabel && originalLabel.length > 1) {
        if (circle) circle.setAttribute('r', '9');
        node.innerHTML = formatLabel(originalLabel);
        node.setAttribute('style', 'font-weight: bold;');
      }
    });
  }
};

const refreshPlots = async () => {
  const res = props.data;
  if (!res) return;
  await nextTick();

  if (activeTab.value === 'base' && baseContainer.value) {
    drawPlot(baseContainer.value, {
      structure: res.structure,
      sequence: res.sequence_db?.replace(/[a-z0-9]+/g, "_"),
    });
  } else if (activeTab.value === 'modified' && modifiedContainer.value) {
    const parsedArray = res.parseSequence || [];
    const placeholderSequence = parsedArray.map((s: any) => s[s.length - 1]).join('');
    let colorStr = '';
    parsedArray.forEach((unit: any, i: number) => {
      if (unit.length > 1 || !["A", "C", "G", "U"].includes(unit)) {
        colorStr += `${i + 1}:#ACBFE6 `;
      }
    });
    drawPlot(modifiedContainer.value, {
      structure: res.structure,
      sequence: placeholderSequence,
      color: colorStr
    }, parsedArray);
  }
};



watch(() => props.data, refreshPlots, { deep: true });
onMounted(refreshPlots);
</script>

<!-- <style scoped>
.rna-canvas {
  width: 100%;
  height: 600px;
  display: flex;
  justify-content: center;
  align-items: center;
  background-color: #fff;
}

/* 穿透修改 SVG 内部样式 (Vue3 使用 :deep) */
:deep(circle[node_type="nucleotide"]) {
  stroke: #ccc;
  stroke-width: 1;
  fill: white;
}

:deep(text[label_type="nucleotide"]), 
:deep(text[label_type="label"]) {
  font-weight: bolder;
  font-family: sans-serif;
  font-size: 0.4em;
  fill: #646464; /* SVG 使用 fill 而不是 color */
  text-anchor: middle;
  dominant-baseline: central;
}

:deep(circle[node_type="label"]) {
  display: none;
}

:deep(line[class*="fornac-transparent"]),
:deep(text[class*="fornac-transparent"]) {
  display: none;
}

:deep(text.fornac-nodeLabel) {
    /* 采用窄体字体可以有效减少水平空间的占用 */
    font-family: "Arial Narrow", Arial, sans-serif;
    font-size: 9px !important;
    text-anchor: middle;
}

/* 确保高亮圆圈的层级和颜色 */
:deep(circle[node_type="nucleotide"]) {
    transition: r 0.3s ease; /* 增加圆圈变大的过渡动画 */
}
</style> -->

<style scoped>
/* MyStructure.vue 样式修正 */

.rna-canvas {
  width: 100%;
  height: 600px;
  display: flex;
  justify-content: center;
  align-items: center;
  background-color: #fff;
}

/* 💡 核心修复：防止 Tailwind 干扰 SVG 文字位置 */
:deep(text[label_type="nucleotide"]), 
:deep(text[label_type="label"]),
:deep(text.fornac-nodeLabel) {
  /* 1. 必须强制设为 1，否则会被 Tailwind 的 1.5 顶上去 */
  line-height: 1 !important; 
  
  /* 2. 居中定位指令 */
  dominant-baseline: central !important; 
  text-anchor: middle !important;
  
  /* 3. 字体微调：使用老代码习惯的字体 */
  font-family: Arial, Helvetica, sans-serif !important;
  font-weight: 800 !important;
  
  /* 4. 这里的字号建议锁定在 8px-9px 之间 */
  font-size: 8.5px !important; 
  fill: #334155 !important;
  
  /* 防止文字影响鼠标交互 */
  pointer-events: none;
}

/* 💡 针对部分浏览器可能存在的“偏上”问题，手动补一个极小的偏移 */
:deep(text.fornac-nodeLabel) {
    transform: translateY(0.5px); 
}

:deep(circle[node_type="nucleotide"]) {
  stroke: #cbd5e1;
  stroke-width: 1;
  fill: white;
  transition: r 0.3s ease;
}

/* 隐藏干扰元素 */
:deep(circle[node_type="label"]),
:deep(.fornac-transparent),
:deep(.fornac-numbering) {
  display: none !important;
}

/* 优化圆圈变大的动画 */
:deep(circle[node_type="nucleotide"]:hover) {
    stroke: var(--color-primary); /* 悬浮时显示主题色边框 */
    stroke-width: 1.5;
}

</style>