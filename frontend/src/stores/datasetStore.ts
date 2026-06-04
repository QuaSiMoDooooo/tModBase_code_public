import { defineStore } from "pinia";
import { DatasetService } from "@/services/datasetService";
import type { DatasetRecord } from "@/types/dataset"; // 确保这个路径有我们之前定义的接口
import { transformDatasetItem } from "@/utils/transformers";
import { tracker } from "@/utils/tracker";

export const useDatasetStore = defineStore('dataset', {
  state: () => ({
    tableData: [] as DatasetRecord[],
    loading: false,
    // 筛选状态放在 Store 方便持久化
    selectedSample: [] as string[],
    selectedTechnology: [] as string[],
  }),

  actions: {
    async fetchList() {
      this.loading = true;
      try {
        // 💡 关键：DatasetService 已经把清洗后的【数组】传回来了
        // 所以这里直接接收，不要写 const { data }
        const cleanData = await DatasetService.getDatasetEntry();
        
        // 直接赋值给 tableData
        this.tableData = cleanData || [];
        
        // 此时 this.tableData.length 就不再是 undefined 了
        tracker.trackFilter('DatasetList', { total: this.tableData.length });
        
        console.log("✅ Store 数据填充成功，条数:", this.tableData.length);
      } catch (error) {
        console.error("Store Fetch Error:", error);
      } finally {
        this.loading = false;
      }
    }
  }
});
