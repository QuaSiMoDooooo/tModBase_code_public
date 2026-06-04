import { defineStore } from "pinia";
import { ModificationViewService, type ModomicsRow, type ModificationSummary, type RelatedEnzymeRow } from "@/services/modificationViewService";
import type { SummaryItem } from "@/components/MySummary.vue";

const toPubChemUrl = (v: string) => {
  const raw = String(v || "").trim();
  if (!raw) return "";
  if (raw.startsWith("http://") || raw.startsWith("https://")) return raw;
  return `https://pubchem.ncbi.nlm.nih.gov/compound/${encodeURIComponent(raw)}`;
};

export const useModificationViewStore = defineStore("modificationView", {
  state: () => ({
    loading: false,
    modName: "" as string,
    summary: null as ModificationSummary | null,
    summaryItems: [] as SummaryItem[],
    enzymeRows: [] as RelatedEnzymeRow[],
    modomicsRows: [] as ModomicsRow[],
  }),

  actions: {
    buildSummaryItems() {
      const s = this.summary;
      if (!s) {
        this.summaryItems = [];
        return;
      }

      const catArr = ModificationViewService.splitSemi(s.mod_category);
      const relatedEnz = ModificationViewService.splitSemi(s.mod_related_enzyme_human);
      const pubchemUrl = toPubChemUrl(s.mod_PubChem);

      const items: SummaryItem[] = [
        { label: "name", type: "html", value: ModificationViewService.formatModHtml(s.mod_name) },
        { label: "full name", value: s.mod_full_name },
        { label: "reference", value: s.mod_reference },
        { label: "category", type: "array", value: catArr },
        { label: "site", value: s.mod_site },
      ];

      if (pubchemUrl) {
        items.push({ label: "pubchem", type: "link", linkType: "out", value: [s.mod_PubChem], url: [pubchemUrl] });
      }

      if (s.mod_id) {
        items.push({
          label: "modomics",
          type: "link",
          linkType: "out",
          value: [s.mod_name],
          url: [`https://iimcb.genesilico.pl/modomics/modifications/${encodeURIComponent(String(s.mod_id))}/`],
        });
      }

      if (relatedEnz.length > 0) {
        items.push({
          label: "related enzyme",
          type: "link",
          linkType: "in",
          value: relatedEnz,
          url: relatedEnz.map((e) => `/enzyme-view?name=${encodeURIComponent(e)}`),
        });
      }

      this.summaryItems = items;
    },

    async fetchAll(name: string) {
      this.modName = name;
      if (!name) return;
      this.loading = true;
      try {
        const [summary, enzymes, modomics] = await Promise.all([
          ModificationViewService.fetchModificationSummary(name),
          ModificationViewService.fetchRelatedEnzymes(name),
          ModificationViewService.fetchModomicsByName(name),
        ]);
        this.summary = summary;
        this.enzymeRows = enzymes;
        this.modomicsRows = modomics;
        this.buildSummaryItems();
      } finally {
        this.loading = false;
      }
    },
  },
});

