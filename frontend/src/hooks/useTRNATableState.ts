import { ref, computed, shallowRef } from 'vue';
import { useStorage, refDebounced, useWindowSize } from '@vueuse/core';

export function useTRNATableState(initialRows: any) {
  const thresholdArr = useStorage<number[]>('tmod-threshold', [10]);
  const signalMode = useStorage<'mismatch' | 'stop'>('tmod-mode', 'mismatch');
  const filterName = ref('');
  const debouncedThreshold = refDebounced(thresholdArr, 50);
  const { height: windowHeight } = useWindowSize();
  const dynamicHeight = computed(() => {
    const val = windowHeight.value - 150; 
    return val > 500 ? val : 500; 
    });
  const isVisible = ref(false);
  const hoverItem = ref<any>(null);
  const virtualAnchor = shallowRef<any>(null);

  const openPopover = (item: any, anchor: any) => {
    if (!item || !anchor) {
      isVisible.value = false;
      hoverItem.value = null;
      virtualAnchor.value = null;
      return;
    }
    hoverItem.value = item;
    virtualAnchor.value = anchor;
    isVisible.value = true;
  };

  const processedData = computed(() => {
    // 💡 确保获取阈值数值 (Shadcn Slider 是数组)
    const thresholdValue = (debouncedThreshold.value?.[0] ?? 10) / 100;
    const rawRows = initialRows.value || [];

    return rawRows.map((row: any) => {
      if (!row || !row.sequence) return row;

      const seqs = row.sequence.split('');
      const mods = row.modomics ? row.modomics.split(';') : [];
      // 💡 对应 Service 层 processRawData 映射后的字段
      const stops = Array.isArray(row.stop) ? row.stop : []; 
      const mismatches = Array.isArray(row.mismatch) ? row.mismatch : []; 

      // 💡 100% 还原老代码分母逻辑
      const totalStop = stops.reduce((acc: number, cur: any) => acc + (parseFloat(cur) || 0), 0);

      const processedSequence = seqs.map((charBase: string, index: number) => {
        // 💡 核心对齐：回归物理索引，绝对不跳位
        const currentMismatchArr = Array.isArray(mismatches[index]) ? mismatches[index] : [0,0,0,0];
        const currentStopRaw = stops[index] ?? 0;

        let currentRate = 0;
        if (signalMode.value === 'mismatch') {
          currentRate = Math.max(...currentMismatchArr);
        } else {
          currentRate = totalStop > 0 ? (parseFloat(currentStopRaw) / totalStop) : 0;
        }

        // 判定判定逻辑 (100% 对齐老代码)
        const isHighSignal = currentRate >= thresholdValue;
        const modAtPos = mods[index] || '';
        const isRegular = ['A', 'C', 'G', 'U', '-'].includes(modAtPos);
        const hasModification = modAtPos !== '' && !isRegular;

        let status: 'normal' | 'high-mis' | 'mod' | 'high-mis-mod' = 'normal';
        if (isHighSignal && hasModification) status = 'high-mis-mod';
        else if (isHighSignal) status = 'high-mis';
        else if (hasModification) status = 'mod';

        return {
          base: charBase,
          status,
          mod: modAtPos,
          idx: index,
          mismatchRaw: currentMismatchArr,
          stopCount: parseFloat(currentStopRaw) || 0,
          rate: currentRate * 100
        };
      });
      return { ...row, processedSequence };
    });
  });

  return { thresholdArr, signalMode, filterName, dynamicHeight, isVisible, hoverItem, virtualAnchor, processedData, openPopover };
}
