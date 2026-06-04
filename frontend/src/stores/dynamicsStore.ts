import { defineStore } from "pinia";
import { DatasetService } from "@/services/datasetService";
import { DynamicsService, type LcmsRow } from "@/services/dynamicsService";
import type { DatasetRecord } from "@/types/dataset";

type DatasetTreeHeader = {
  id: string;
  isHeader: true;
  title: string;
  groupKey: "g1" | "g2" | "g3";
  Dataset: string;
  Species: string;
  Sample: string;
  Technology: string;
  Treatment: string;
  GSE: string;
  UnderConstruction: boolean;
  children: DatasetTreeRow[];
};

type DatasetTreeLeaf = DatasetRecord & { isHeader?: false };

export type DatasetTreeRow = DatasetTreeHeader | DatasetTreeLeaf;

const isHeaderRow = (row: DatasetTreeRow): row is DatasetTreeHeader => {
  return (row as DatasetTreeHeader).isHeader === true;
};

const sortRows = (rows: DatasetRecord[]) => {
  return [...rows].sort((a, b) => String(a.Dataset).localeCompare(String(b.Dataset)));
};

const buildDatasetTree = (all: DatasetRecord[]): DatasetTreeRow[] => {
  const rows1: DatasetRecord[] = [];
  const rows2: DatasetRecord[] = [];
  const rows3: DatasetRecord[] = [];

  for (const item of all) {
    const ds = String(item.Dataset || "");
    if (ds.includes("DM_MMU_T-cell")) rows1.push(item);
    else if (ds.includes("DM_MMU_MC57G")) rows2.push(item);
    else if (["AQ_MTU_S4", "AQ_MTU_S0", "AQ_MTU_S10"].includes(ds)) rows3.push(item);
  }

  const emptyLeaf: DatasetRecord = {
    Dataset: "",
    Species: "",
    Sample: "",
    Technology: "",
    Treatment: "",
    GSE: "",
    GSM: "",
    SRR: "",
    TechnologyClass: "",
    UnderConstruction: false,
  };

  const mkHeader = (groupKey: "g1" | "g2" | "g3", title: string, children: DatasetRecord[]): DatasetTreeHeader => ({
    id: groupKey,
    isHeader: true,
    title,
    groupKey,
    ...emptyLeaf,
    Dataset: title,
    children: sortRows(children) as DatasetTreeRow[],
  });

  return [mkHeader("g1", "DM_MMU_T-cell", rows1), mkHeader("g2", "DM_MMU_MC57G", rows2), mkHeader("g3", "AQ_MTU", rows3)];
};

export const useDynamicsStore = defineStore("dynamics", {
  state: () => ({
    loadingDatasets: false,
    loadingLcms: false,
    datasetTree: [] as DatasetTreeRow[],
    lcmsRows: [] as LcmsRow[],

    lcmsPage: { limit: 50, offset: 0 },
    lcmsTotalCount: 0,
    lcmsHasMore: false,

    expandedRowKeys: [] as string[],
    showGroups: { g1: true, g2: false, g3: false } as Record<"g1" | "g2" | "g3", boolean>,
  }),

  getters: {
    datasetTreeVisible(state) {
      return state.datasetTree
        .filter(isHeaderRow)
        .map((header) => {
          const visible = state.showGroups[header.groupKey];
          return visible ? header : { ...header, children: [] };
        });
    },
  },

  actions: {
    async fetchDatasets() {
      this.loadingDatasets = true;
      try {
        const list = await DatasetService.getDatasetEntry();
        this.datasetTree = buildDatasetTree(Array.isArray(list) ? list : []);
      } finally {
        this.loadingDatasets = false;
      }
    },

    async fetchLcms(params?: { limit?: number; offset?: number }) {
      this.loadingLcms = true;
      try {
        const { items, totalCount, hasMore } = await DynamicsService.getLcms({
          limit: params?.limit ?? this.lcmsPage.limit,
          offset: params?.offset ?? this.lcmsPage.offset,
        });
        this.lcmsRows = items;
        this.lcmsTotalCount = totalCount;
        this.lcmsHasMore = hasMore;
        this.lcmsPage = { limit: params?.limit ?? this.lcmsPage.limit, offset: params?.offset ?? this.lcmsPage.offset };
      } finally {
        this.loadingLcms = false;
      }
    },

    async fetchAll() {
      await Promise.all([this.fetchDatasets(), this.fetchLcms()]);
    },
  },
});
