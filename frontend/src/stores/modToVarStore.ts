import { defineStore } from "pinia";
import { ref, shallowRef } from "vue";
import { ModToVarService, type ModToVarRow } from "@/services/modToVarService";

export const useModToVarStore = defineStore("modToVar", () => {
  const loading = ref(false);
  const rows = shallowRef<ModToVarRow[]>([]);

  const fetchSnpData = async () => {
    if (rows.value.length > 0) return;
    loading.value = true;
    try {
      rows.value = await ModToVarService.fetchAllSnps();
    } finally {
      loading.value = false;
    }
  };

  return { loading, rows, fetchSnpData };
});
