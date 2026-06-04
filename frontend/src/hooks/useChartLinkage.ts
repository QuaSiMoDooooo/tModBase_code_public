// src/hooks/useChartLinkage.ts
import { watch } from 'vue';
// import type { ShallowedRef } from 'vue';

export function useChartLinkage(
  source: any, // ECharts 实例的 shallowRef
  target: any, 
  linkageLogic: (s: any, t: any) => void
) {
  watch([source, target], ([sInst, tInst]) => {
    if (sInst && tInst) {
      linkageLogic(sInst, tInst);
    }
  }, { immediate: true });
}
