import { defineStore } from "pinia";
import { exportToCSV } from "@/utils/export";
import { ModificationEntryService, type ModificationEntryRow } from "@/services/modificationEntryService";

type SearchModel = {
  name: string;
  full_name: string;
  reference: string;
  category: string;
  site: string;
};

type QuickFilters = {
  reference: string[];
  category: string[];
  site: string[];
};

export const useModificationEntryStore = defineStore("modificationEntry", {
  state: () => ({
    rows: [] as ModificationEntryRow[],
    loading: false,
    search: {
      name: "",
      full_name: "",
      reference: "",
      category: "",
      site: "",
    } as SearchModel,
    quickFilters: {
      reference: [] as string[],
      category: [] as string[],
      site: [] as string[],
    } as QuickFilters,
    options: {
      reference: ["A", "C", "G", "U"] as string[],
      category: ["methylation", "pseudouridine", "others"] as string[],
      site: ["N1", "N2", "N3", "N4", "N5", "N6", "N7", "sugar", "others"] as string[],
    },
  }),

  getters: {
    filteredRows: (state) => {
      const filterFn = (data: string, searchStr: string) => {
        if (!searchStr) return true;
        if (!data) return false;
        const keywords = searchStr
          .toLowerCase()
          .split(",")
          .map((k) => k.trim())
          .filter(Boolean);
        const dataValues = String(data)
          .toLowerCase()
          .split(";")
          .map((d) => d.trim())
          .filter(Boolean);
        return keywords.some((kw) => dataValues.some((dv) => dv.includes(kw)));
      };

      return state.rows.filter((row) => {
        return (
          filterFn(row.name, state.search.name) &&
          filterFn(row.full_name, state.search.full_name) &&
          filterFn(row.reference, state.search.reference) &&
          filterFn(row.category, state.search.category) &&
          filterFn(row.site, state.search.site)
        );
      });
    },
  },

  actions: {
    async loadList() {
      this.loading = true;
      try {
        this.rows = await ModificationEntryService.fetchModificationEntries();
        const opts = ModificationEntryService.getOptionsFromRows(this.rows);
        if (opts.category.length > 0) this.options.category = opts.category;
        if (opts.site.length > 0) this.options.site = opts.site;
      } finally {
        this.loading = false;
      }
    },

    syncRef() {
      this.search.reference = this.quickFilters.reference.join(",");
    },

    syncCategory() {
      this.search.category = this.quickFilters.category.join(",");
    },

    syncSite() {
      this.search.site = this.quickFilters.site.join(",");
    },

    downloadCSV(rows: ModificationEntryRow[], fileName = "tmodbase_modification.csv") {
      exportToCSV(ModificationEntryService.formatExportRows(rows), fileName);
    },
  },
});

