import { defineStore } from "pinia";
import { ENZYME_DICT, TrnaExpressionService, type TrnaExpressionSeries } from "@/services/trnaExpressionService";

export const useTrnaExpressionStore = defineStore("trnaExpression", {
  state: () => ({
    selectedTrna: "tRNA-Ala-AGC-8",
    normalization: true,
    loading: false,
    seriesData: [] as TrnaExpressionSeries[],
  }),

  getters: {
    relatedEnzymes: (state) => ENZYME_DICT[state.selectedTrna] || ([] as string[]),
  },

  actions: {
    async updateChartData() {
      if (!this.selectedTrna) return;
      this.loading = true;
      try {
        this.seriesData = await TrnaExpressionService.getProcessedTrnaData(
          this.selectedTrna,
          this.normalization,
          this.relatedEnzymes
        );
      } finally {
        this.loading = false;
      }
    },
  },
});

