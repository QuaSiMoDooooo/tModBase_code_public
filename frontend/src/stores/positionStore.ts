import { defineStore } from "pinia";
import { PositionService, type PositionRow, type PositionSpecies } from "@/services/positionService";
import { exportToCSV } from "@/utils/export";

export const usePositionStore = defineStore("position", {
  state: () => ({
    rows: [] as PositionRow[],
    loading: false,
    selectedSpecies: "Homo sapiens" as PositionSpecies,
  }),

  actions: {
    async loadData(species?: PositionSpecies) {
      if (species) this.selectedSpecies = species;
      this.loading = true;
      try {
        this.rows = await PositionService.fetchPositionList(this.selectedSpecies);
      } finally {
        this.loading = false;
      }
    },

    downloadCSV(rows: PositionRow[], fileName = "position_data.csv") {
      exportToCSV(PositionService.formatExportData(rows), fileName);
    },
  },
});

