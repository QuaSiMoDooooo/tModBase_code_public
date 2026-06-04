import { defineStore } from "pinia";
import { computed, ref, shallowRef } from "vue";
import { DownloadService, type DatasetEntryRow } from "@/services/downloadService";

type DownloadKey = "hg38" | "mm39" | "all_views" | "dataset_entities" | null;

export const useDownloadStore = defineStore("download", () => {
  const loadingTable = ref(false);
  const downloading = ref<DownloadKey>(null);

  const tableData = shallowRef<DatasetEntryRow[]>([]);

  const loading = computed(() => loadingTable.value || downloading.value !== null);

  const loadTableData = async () => {
    loadingTable.value = true;
    try {
      tableData.value = await DownloadService.fetchDatasetEntries();
    } finally {
      loadingTable.value = false;
    }
  };

  const downloadHg38 = async () => {
    downloading.value = "hg38";
    try {
      const rows = await DownloadService.fetchAllHg38();
      DownloadService.downloadCSV(rows, "hg38.csv");
    } finally {
      downloading.value = null;
    }
  };

  const downloadMm39 = async () => {
    downloading.value = "mm39";
    try {
      const rows = await DownloadService.fetchAllMm39();
      DownloadService.downloadCSV(rows, "mm39.csv");
    } finally {
      downloading.value = null;
    }
  };

  const downloadAllViews = async () => {
    downloading.value = "all_views";
    try {
      const rows = await DownloadService.fetchAllDatasetViews();
      DownloadService.downloadCSV(rows, "all_entity.csv");
    } finally {
      downloading.value = null;
    }
  };

  const downloadSelectedDataset = async (dataset: string) => {
    downloading.value = "dataset_entities";
    try {
      const rows = await DownloadService.fetchDatasetEntities(dataset);
      DownloadService.downloadCSV(rows, `${dataset || "dataset"}.csv`);
    } finally {
      downloading.value = null;
    }
  };

  return {
    tableData,
    loading,
    loadingTable,
    downloading,
    loadTableData,
    downloadHg38,
    downloadMm39,
    downloadAllViews,
    downloadSelectedDataset,
  };
});

