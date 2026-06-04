import { defineStore } from "pinia";
import { shallowRef, ref } from "vue";
import { ModToTsrnaService, type TsModificationRow, type TsRow } from "@/services/modToTsrnaService";

export const useModToTsrnaStore = defineStore("modToTsrna", () => {
  const loading1 = ref(false);
  const loading2 = ref(false);
  const rows1 = shallowRef<TsRow[]>([]);
  const rows2 = shallowRef<TsModificationRow[]>([]);

  const fetchAllData = async () => {
    if (rows1.value.length > 0 && rows2.value.length > 0) return;
    loading1.value = true;
    loading2.value = true;
    try {
      const [list1, list2] = await Promise.all([ModToTsrnaService.fetchAllTs(), ModToTsrnaService.fetchTsModifications()]);
      rows1.value = list1;
      rows2.value = list2;
    } finally {
      loading1.value = false;
      loading2.value = false;
    }
  };

  return { loading1, loading2, rows1, rows2, fetchAllData };
});

