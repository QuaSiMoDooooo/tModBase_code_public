<script setup lang="ts">
import { ref, onMounted, watch } from 'vue';
import { useDevicePixelRatio } from '@vueuse/core';

const props = withDefaults(defineProps<{
  data: any[];
  charWidth?: number;
  rowHeight?: number;
}>(), { charWidth: 10.2, rowHeight: 28 });

const emit = defineEmits(['base-hover']);
const canvasRef = ref<HTMLCanvasElement | null>(null);
const { pixelRatio } = useDevicePixelRatio();
const charCache = new Map<string, HTMLCanvasElement>();

// 💡 锁死 OFFSET 与父组件 Padding 一致
const OFFSET = 8.5;

const getStatusColor = (status: string) => {
  if (status === 'high-mis-mod') return '#FF6A3D';
  if (status === 'high-mis') return '#182978';
  if (status === 'mod') return '#F4DB7D';
  return 'transparent';
};

const createCharCache = () => {
  const { charWidth, rowHeight } = props;
  const bases = ['A', 'C', 'G', 'T', 'U', 'N', '-', '.'];
  const statuses = ['normal', 'high-mis', 'mod', 'high-mis-mod'] as const;
  charCache.clear();
  statuses.forEach(status => {
    bases.forEach(char => {
      const offCanvas = document.createElement('canvas');
      offCanvas.width = charWidth * pixelRatio.value;
      offCanvas.height = rowHeight * pixelRatio.value;
      const oCtx = offCanvas.getContext('2d')!;
      oCtx.scale(pixelRatio.value, pixelRatio.value);
      const bgColor = getStatusColor(status);
      if (bgColor !== 'transparent') { oCtx.fillStyle = bgColor; oCtx.fillRect(0, 0, charWidth, rowHeight); }
      oCtx.font = `600 17px "Courier New", monospace`;
      oCtx.textAlign = 'center';
      oCtx.textBaseline = 'middle';
      oCtx.fillStyle = (status === 'high-mis' || status === 'high-mis-mod') ? '#FFFFFF' : '#303133';
      oCtx.fillText(char, charWidth / 2, rowHeight / 2 + 1);
      if (status.includes('mod')) {
        oCtx.strokeStyle = (status === 'high-mis-mod') ? '#FFFFFF' : '#303133';
        oCtx.lineWidth = 1.5;
        oCtx.beginPath(); oCtx.moveTo(1, rowHeight - 4); oCtx.lineTo(charWidth - 1, rowHeight - 4); oCtx.stroke();
      }
      charCache.set(`${char}-${status}`, offCanvas);
    });
  });
};

const draw = () => {
  const canvas = canvasRef.value;
  if (!canvas || !props.data.length) return;
  const ctx = canvas.getContext('2d', { alpha: false })!;
  const { charWidth, rowHeight } = props;
  const totalWidth = props.data.length * charWidth + OFFSET;
  if (canvas.width !== totalWidth * pixelRatio.value) {
    canvas.width = totalWidth * pixelRatio.value;
    canvas.height = rowHeight * pixelRatio.value;
    canvas.style.width = `${totalWidth}px`;
    canvas.style.height = `${rowHeight}px`;
  }
  ctx.fillStyle = '#FFFFFF';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  props.data.forEach((item, i) => {
    const cachedImg = charCache.get(`${item.base}-${item.status}`);
    if (cachedImg) {
      // 💡 绘制时应用 OFFSET
      ctx.drawImage(cachedImg, (OFFSET + i * props.charWidth) * pixelRatio.value, 0);
    }
  });
};

const handleMouseMove = (e: MouseEvent) => {
  if (!canvasRef.value) return;
  const rect = canvasRef.value.getBoundingClientRect();
  const x = e.clientX - rect.left - OFFSET; // 💡 鼠标判定减去 OFFSET
  const idx = Math.floor(x / props.charWidth);
  const item = props.data[idx];

  if (item && idx >= 0) {
    const virtualAnchor = {
      getBoundingClientRect: () => ({
        width: props.charWidth, height: 28,
        top: rect.top, bottom: rect.top + 28,
        left: rect.left + OFFSET + idx * props.charWidth, // 💡 弹窗位置加上 OFFSET
        right: rect.left + OFFSET + (idx + 1) * props.charWidth,
        x: rect.left + OFFSET + idx * props.charWidth, y: rect.top
      })
    };
    emit('base-hover', item, virtualAnchor);
  } else {
    emit('base-hover', null, null);
  }
};

const handleMouseLeave = () => emit('base-hover', null, null);
watch(() => props.data, () => draw(), { deep: true });
onMounted(() => { createCharCache(); draw(); });
</script>

<template>
  <div class="canvas-seq-wrapper">
    <canvas ref="canvasRef" class="crisp-canvas" @mousemove="handleMouseMove" @mouseleave="handleMouseLeave"></canvas>
  </div>
</template>

<style scoped>
.canvas-seq-wrapper { height: 28px; display: flex; align-items: center; overflow: hidden; }
.crisp-canvas { display: block; cursor: crosshair; image-rendering: -webkit-optimize-contrast; image-rendering: crisp-edges; }
</style>
