import { defineStore } from "pinia";
import { TrnaEntryService, type ModomicsRow, type TrnaEntryRow, type TrnaSpecies } from "@/services/trnaEntryService";

export const useTrnaEntryStore = defineStore("trnaEntry", {
  state: () => ({
    loading: false,
    trnaRows: [] as TrnaEntryRow[],
    modomicsRows: [] as ModomicsRow[],
  }),

  actions: {
    async initPageData(species: TrnaSpecies) {
      this.loading = true;
      try {
        const [trnaRows, modomicsRows] = await Promise.all([
          TrnaEntryService.fetchTrnaList(species),
          TrnaEntryService.fetchModomicsList(species),
        ]);
        this.trnaRows = trnaRows;
        this.modomicsRows = modomicsRows;
      } finally {
        this.loading = false;
      }
    },
  },
});

