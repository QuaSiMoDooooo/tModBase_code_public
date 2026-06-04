import { defineStore } from "pinia";
import { ModToDiseaseService, type DiseaseGroupRow, type DiseaseRawRow } from "@/services/modToDiseaseService";

export const useModToDiseaseStore = defineStore("modToDisease", {
  state: () => ({
    tableData: [] as DiseaseGroupRow[],
    flatRows: [] as DiseaseRawRow[],
    loading: false,
  }),

  actions: {
    async fetchDiseaseData() {
      this.loading = true;
      try {
        const flat = await ModToDiseaseService.fetchAllDiseases();
        this.flatRows = flat;
        this.tableData = ModToDiseaseService.buildTree(flat);
      } finally {
        this.loading = false;
      }
    },
  },
});

