import { defineStore } from "pinia";
import type { SummaryItem } from "@/components/MySummary.vue";
import { EnzymeViewService, type EnzymeSummary, type RelatedModificationRow } from "@/services/enzymeViewService";

const toUniprotUrl = (v: string) => {
  const raw = String(v || "").trim();
  if (!raw) return "";
  if (raw.startsWith("http://") || raw.startsWith("https://")) return raw;
  return `https://www.uniprot.org/uniprotkb/${encodeURIComponent(raw)}/entry`;
};

export const useEnzymeViewStore = defineStore("enzymeView", {
  state: () => ({
    loading: false,
    enzymeName: "" as string,
    summary: null as EnzymeSummary | null,
    summaryItems: [] as SummaryItem[],
    relatedMods: [] as RelatedModificationRow[],
  }),

  actions: {
    buildSummaryItems() {
      const s = this.summary;
      if (!s) {
        this.summaryItems = [];
        return;
      }

      const catArr = EnzymeViewService.splitSemi(s.category);
      const typeArr = EnzymeViewService.splitSemi(s.type);
      const uniprotUrl = toUniprotUrl(s.uniprot);

      const items: SummaryItem[] = [
        { label: "name", value: s.enz_name },
        { label: "full name", value: s.full_name },
        { label: "category", type: "array", value: catArr },
        { label: "type", type: "array", value: typeArr },
      ];

      if (uniprotUrl) {
        items.push({ label: "uniprot", type: "link", linkType: "out", value: [s.uniprot], url: [uniprotUrl] });
      }

      this.summaryItems = items;
    },

    async fetchAll(name: string) {
      this.enzymeName = String(name || "").trim();
      if (!this.enzymeName) return;
      this.loading = true;
      try {
        const [summary, relatedMods] = await Promise.all([
          EnzymeViewService.fetchEnzymeSummary(this.enzymeName),
          EnzymeViewService.fetchRelatedModifications(this.enzymeName),
        ]);
        this.summary = summary;
        this.relatedMods = relatedMods;
        this.buildSummaryItems();
      } finally {
        this.loading = false;
      }
    },
  },
});

