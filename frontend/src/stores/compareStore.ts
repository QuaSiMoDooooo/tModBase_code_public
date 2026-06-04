import { defineStore } from "pinia";
import { DatasetService } from "@/services/datasetService";
import { CompareService, type CompareMode, type PositionAnalysisRow, type ScatterPoint } from "@/services/compareService";
import type { DatasetRecord } from "@/types/dataset";

export const useCompareStore = defineStore("compare", {
  state: () => ({
    selectedSpecies: "Homo sapiens" as "Homo sapiens" | "Mus musculus" | "Saccharomyces cerevisiae",
    loading: false,
    datasetRows: [] as DatasetRecord[],
    selectedDatasets: [] as DatasetRecord[],
    mode: "intersection" as CompareMode,
    resultRows: [] as PositionAnalysisRow[],
    chartData: [] as ScatterPoint[],
    lastTraceId: "" as string,
    uploadedFile: null as File | null,
    uploadedDatasetA: "" as string,
    uploadedDatasetB: "" as string,
  }),

  getters: {
    selectedCount(state) {
      return state.selectedDatasets.length;
    },
    canCompare(state) {
      return (state.selectedDatasets.length === 2 || !!state.uploadedFile) && !state.loading;
    },
    datasetA(state) {
      if (state.selectedDatasets.length === 2) return state.selectedDatasets[0]?.Dataset || "";
      return state.uploadedDatasetA || "DatasetA";
    },
    datasetB(state) {
      if (state.selectedDatasets.length === 2) return state.selectedDatasets[1]?.Dataset || "";
      return state.uploadedDatasetB || "DatasetB";
    },
  },

  actions: {
    async loadDatasets() {
      this.loading = true;
      try {
        const all = await DatasetService.getDatasetEntry();
        this.datasetRows = CompareService.filterDatasetsBySpecies(all, this.selectedSpecies);
        this.selectedDatasets = [];
      } finally {
        this.loading = false;
      }
    },

    setSelectedDatasets(rows: DatasetRecord[]) {
      const list = Array.isArray(rows) ? rows : [];
      this.selectedDatasets = list.slice(0, 2);
    },

    clearSelection() {
      this.selectedDatasets = [];
    },

    setUploadedFile(file: File | null) {
      this.uploadedFile = file;
      this.uploadedDatasetA = "";
      this.uploadedDatasetB = "";
    },

    clearUploadedFile() {
      this.uploadedFile = null;
      this.uploadedDatasetA = "";
      this.uploadedDatasetB = "";
    },

    async runCompare(mode: CompareMode) {
      this.mode = mode;
      this.loading = true;
      try {
        if (this.selectedDatasets.length === 2) {
          const dsA = this.selectedDatasets[0].Dataset;
          const dsB = this.selectedDatasets[1].Dataset;
          const { tableRows, chartData, traceId } = await CompareService.getPositionAnalysis(dsA, dsB, mode);
          this.resultRows = tableRows;
          this.chartData = chartData;
          this.lastTraceId = traceId || "";
          return;
        }

        if (this.uploadedFile) {
          const { tableRows, chartData, datasetA, datasetB, traceId } = await CompareService.uploadCustomCsv(this.uploadedFile, mode);
          this.resultRows = tableRows;
          this.chartData = chartData;
          this.uploadedDatasetA = datasetA || this.uploadedDatasetA;
          this.uploadedDatasetB = datasetB || this.uploadedDatasetB;
          this.lastTraceId = traceId || "";
          return;
        }

        throw new Error("Please select 2 datasets or upload a CSV");
      } finally {
        this.loading = false;
      }
    },
  },
});
