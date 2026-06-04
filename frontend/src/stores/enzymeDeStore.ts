import { defineStore } from "pinia";
import { EnzymeDeService, type RmpDERow, type VolcanoPoint } from "@/services/enzymeDeService";
import { PROJECT_LIST } from "@/services/trnaDeService";

export type EnzymeDeFilters = {
  project: string;
  name: string;
  logFC: string;
  p_value: string;
  adj_p_value: string;
};

const includesCI = (val: unknown, search: string) => {
  const s = String(search || "").trim().toLowerCase();
  if (!s) return true;
  return String(val ?? "").toLowerCase().includes(s);
};

export const useEnzymeDeStore = defineStore("enzymeDe", {
  state: () => ({
    loading: false,
    selectedProject: "CESC",
    projectList: PROJECT_LIST as unknown as Array<{ abbr: string; name: string }>,
    allRows: [] as RmpDERow[],
    filteredRows: [] as RmpDERow[],
    displayRows: [] as RmpDERow[],
    totalCount: 0,
    chartData: [] as VolcanoPoint[],
    selectedName: "" as string,
  }),

  actions: {
    applyFilter(filters: EnzymeDeFilters) {
      this.filteredRows = this.allRows.filter((r) => {
        return (
          includesCI(r.project, filters.project) &&
          includesCI(r.name, filters.name) &&
          includesCI(r.logFC, filters.logFC) &&
          includesCI(r.p_value, filters.p_value) &&
          includesCI(r.adj_p_value, filters.adj_p_value)
        );
      });
      this.totalCount = this.filteredRows.length;
      this.updateDisplayRows(1, 10);
      this.chartData = this.filteredRows.map((r) => ({
        name: r.name,
        value: [Number(r.logFC) || 0, r.p_value > 0 ? -Math.log10(r.p_value) : 0],
      }));
      if (this.selectedName && !this.filteredRows.some((r) => r.name === this.selectedName)) {
        this.selectedName = "";
      }
    },

    updateDisplayRows(page: number, size: number) {
      const start = (page - 1) * size;
      this.displayRows = this.filteredRows.slice(start, start + size);
    },

    setSelectedName(name: string) {
      this.selectedName = name;
    },

    async fetchProjectData() {
      this.loading = true;
      try {
        const { rows, chartData } = await EnzymeDeService.getRmpDe(this.selectedProject);
        this.allRows = rows;
        this.filteredRows = rows;
        this.totalCount = rows.length;
        this.updateDisplayRows(1, 10);
        this.chartData = chartData;
        this.selectedName = "";
      } finally {
        this.loading = false;
      }
    },
  },
});

