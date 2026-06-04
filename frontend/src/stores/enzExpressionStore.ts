import { defineStore } from "pinia";
import { EnzExpressionService, type RmpItem } from "@/services/enzExpressionService";

export type CancerSeries = { name: string; color: string; data: number[]; type: "bar" };
export type SampleSourceRow = { name: string; expression: number; sample: "normal" | "tumor" };

export const useEnzExpressionStore = defineStore("enzExpression", {
  state: () => ({
    loading: false,
    raw: [] as RmpItem[],
    cancerSeries: [] as CancerSeries[],
    sampleSource: [] as SampleSourceRow[],
    hoverCancer: "" as string,
    symbol: "" as string,
  }),

  actions: {
    reset() {
      this.raw = [];
      this.cancerSeries = [];
      this.sampleSource = [];
      this.hoverCancer = "";
      this.symbol = "";
    },

    updateSampleData(cancerAbbr: string) {
      this.hoverCancer = cancerAbbr;
      if (!this.raw.length) {
        this.sampleSource = [];
        return;
      }
      this.sampleSource = EnzExpressionService.getSampleSource(this.raw, cancerAbbr);
    },

    async fetch(symbol: string) {
      this.reset();
      const s = String(symbol || "").trim();
      if (!s) return;
      this.symbol = s;
      this.loading = true;
      try {
        const raw = await EnzExpressionService.fetchRmpData(s);
        this.raw = raw;
        this.cancerSeries = EnzExpressionService.getCancerSeries(raw);
        const first = EnzExpressionService.tcgaProjects[0];
        if (first) this.updateSampleData(first);
      } finally {
        this.loading = false;
      }
    },
  },
});

