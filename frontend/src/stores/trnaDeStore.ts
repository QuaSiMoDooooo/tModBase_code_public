import { defineStore } from "pinia";
import { TrnaDeService, type TrnaDERow, type VolcanoPoint } from "@/services/trnaDeService";

export const useTrnaDeStore = defineStore("trnaDe", {
  state: () => ({
    selectedProject: "CESC",
    loading: false,
    rows: [] as TrnaDERow[],
    chartData: [] as VolcanoPoint[],
    lastTraceId: "" as string,
  }),

  actions: {
    async fetchAllData() {
      this.loading = true;
      try {
        const { rows, chartData, traceId } = await TrnaDeService.getTrnaDe(this.selectedProject);
        this.rows = rows;
        this.chartData = chartData;
        this.lastTraceId = traceId || "";
      } finally {
        this.loading = false;
      }
    },
  },
});

