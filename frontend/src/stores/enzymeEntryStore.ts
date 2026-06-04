import { defineStore } from "pinia";
import { EnzymeEntryService, type EnzymeRow } from "@/services/enzymeEntryService";

type ColumnKeywords = {
  name: string;
  full_name: string;
  category: string;
  type: string;
};

export const useEnzymeEntryStore = defineStore("enzymeEntry", {
  state: () => ({
    rows: [] as EnzymeRow[],
    loading: false,
    filters: {
      categoryChecked: [] as string[],
      typeChecked: [] as string[],
      columnKeywords: { name: "", full_name: "", category: "", type: "" } as ColumnKeywords,
    },
    pagination: {
      currentPage: 1,
      pageSize: 10,
    },
  }),

  getters: {
    filteredRows: (state) => {
      const matchColumn = (row: EnzymeRow, field: keyof ColumnKeywords) => {
        const filterStr = String(state.filters.columnKeywords[field] || "").trim().toLowerCase();
        if (!filterStr) return true;
        const searchKeys = filterStr
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean);
        const rowValues = String((row as any)[field] || "")
          .toLowerCase()
          .split(";")
          .map((s) => s.trim())
          .filter(Boolean);
        return searchKeys.some((key) => rowValues.some((val) => val.includes(key)));
      };

      return state.rows.filter((row) => {
        const matchCat =
          state.filters.categoryChecked.length === 0 ||
          state.filters.categoryChecked.some((c) => String(row.category || "").includes(c));
        const matchType =
          state.filters.typeChecked.length === 0 || state.filters.typeChecked.some((t) => String(row.type || "").includes(t));
        return (
          matchCat &&
          matchType &&
          (["name", "full_name", "category", "type"] as const).every((f) => matchColumn(row, f))
        );
      });
    },
  },

  actions: {
    resetPage() {
      this.pagination.currentPage = 1;
    },

    async fetchList() {
      this.loading = true;
      try {
        this.rows = await EnzymeEntryService.fetchEnzymes();
      } finally {
        this.loading = false;
      }
    },
  },
});
