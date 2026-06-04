import { computed } from 'vue';
import { useDataviewStore } from '@/stores/dataviewStore';

export function useTRNAStructure() {
  const store = useDataviewStore();

  const structureData = computed(() => store.trnaRawStructure);
  const loading = computed(() => store.loadingStructure);

  // 💡 核心：将 raw 对象提炼为页面 KV 列表所需格式
  const kvItems = computed(() => {
    const data = structureData.value;
    if (!data) return [];
    
    return [
      { title: "Sequence", value: data.sequence_db },
      { title: "Structure", value: data.structure },
      { title: "Alignment Sequence", value: data.sequence_alignment }
    ];
  });

  const hasModifiedData = computed(() => {
    return !!structureData.value?.modified_sequence;
  });

  return {
    structureData,
    loading,
    hasModifiedData,
    kvItems
  };
}
