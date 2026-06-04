import { DataviewService } from '@/services/dataview';
import { defineStore } from 'pinia';
import type { RawEntityItem, ProcessedData } from '@/types/dataview';
import type { PublicationRow } from '@/types/publicationRow'
import type { SummaryItem } from '@/components/MySummary.vue';

// 解析修饰序列为数组的工具函数
function parseModifiedSequence(seq: any) {
  if (!seq) return [];
    // 正则匹配：匹配 [小写字母和数字组合] + [一个大写字母] 或者 [单个大写字母]
  // 例如：m1G, m2,2G, D, A, m5U
  const regex = /([a-z0-9,]+[A-Z]|[A-Z])/g;
  return seq.match(regex) || [];
}

export const useDataviewStore = defineStore('dataview', {
  state: () => ({
    rawChartData: [],
    processedData: { rows: [], pie: [], stack: [], selector: [] } as ProcessedData,
    top: 10,
    loading: false,
    rows_pub: [] as PublicationRow[],
    currentActiveId: null as string | null, // 💡 记录当前正在加载的 ID
    summaryData: null as any,
    // heatmap
    heatmapRawData: [] as any[],
    loadingHeatmap: false,
    // summary
    trnaSummary: null as any,
    trnaloading: false,
    // trna structure
    trnaRawStructure: null as any,
    loadingStructure: false,

    // 
    trnaStructure: null as any,
    
  }),

  // 💡 Getters 與 State/Actions 平級
  getters: {
    /**
     * 💡 重要：在 Getters 中，必須顯式標註返回類型 [SummaryItem[]]
     * 否則 TypeScript 在複雜 Store 中會推斷失敗，導致 storeToRefs 報錯
     */
    formattedSummary: (state): SummaryItem[] => {
      if (!state.summaryData) return [];
      const d = state.summaryData;
/*
          dataset
          species
          technology
          technology_class
          gse
          gsm
          sample
          treatment
          library_construction
          rt_enzyme
          srr

*/
      return [
        { label: 'Technology', value: d.technology || 'N/A' },
        { label: 'Treatment', value: d.treatment || 'N/A' },
        { label: 'Species', value: d.species || 'N/A'},
        { label: 'Sample', value: d.sample || 'N/A'},
        { label: 'Library Construction', value: d.library_construction || 'N/A'},
        { label: 'RT enzyme', value: d.rt_enzyme || 'N/A' },
        { label: 'Dataset', value: d.dataset || 'N/A'},
        { 
          label: 'GSE', 
          value: d.gse || 'N/A', 
          type: 'link', 
          linkType: 'out',
          url: d.gse ? `https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=${d.gse}`: ''        
        },
        { 
          label: 'GSM', 
          value: d.gsm?.split(';') || [], 
          type: 'link',
          linkType: 'out',
          url: d.gsm?.split(';').map( (id: string) => `https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=${id}`) 
        },
        { 
          label: 'SRR', 
          value: d.srr?.split(';') || [],
          type: 'link',
          linkType: 'out',
          url: d.srr?.split(';').map( (id: string) => `https://www.ncbi.nlm.nih.gov/sra/?term=${id}`) 
        },

      ];
    }

    /*

{
  "data": {
    "dataset_summary": {
      "__typename": "DatasetSummaryList",
      "total_count": 1,
      "items": [
        {
          "id": 1,
          "gse": "GSE152621",
          "gsm": "GSM4618837;GSM4618838;GSM4618842",
          "technology": "mim-tRNA-seq",
          "species": "Saccharomyces cerevisiae",
          "dataset": "mim_SCE_wt",
          "sample": "BY4741",
          "treatment": "WT"
        }
      ]
    }
  }
}

    */

  },
  
  actions: {
    // 核心：強制重置所有可能衝突的狀態
    clearAllStates() {
      this.summaryData = null;
      this.rawChartData = [];
      this.rows_pub = [];
      this.trnaSummary = null; 
      this.trnaRawStructure = null;
    },

    async initAllData(id: string) {
      // 1. 核心锁逻辑
      if (this.loading && this.currentActiveId === id) {
        console.warn(`[Store] Dataset ${id} is already loading, skipping...`);
        return;
      }

      this.loading = true;
      this.currentActiveId = id;
      this.clearAllStates();

      console.log("🚀 [Store] 开始全量加载数据...", id);

      try {
        // 2. 使用解构赋值，彻底避免索引 [0][1] 错位的问题
        const [chartRes, pubRes, summaryRes] = await Promise.allSettled([
          DataviewService.getDatasetView(id),
          DataviewService.fetchPublications(id),
          this.fetchSummary(id) 
        ]);

        // 3. 强力赋值与状态检查
        // 处理图表原始数据
        if (chartRes.status === 'fulfilled' && chartRes.value) {
          this.rawChartData = chartRes.value;
          console.log(`📊 Chart Data 成功: ${this.rawChartData.length} 条`);
        } else {
          console.error("❌ Chart Data 加载失败:", chartRes.status === 'rejected' ? chartRes.reason : '数据为空');
        }

        // 处理文献数据
        if (pubRes.status === 'fulfilled' && pubRes.value) {
          this.rows_pub = pubRes.value;
        }

        // 💡 注意：fetchSummary 是 Action，它已经在内部完成了 this.summaryData 的赋值
        // 这里只需检查它是否成功即可
        if (summaryRes.status === 'rejected') {
          console.error("❌ Summary 加载失败:", summaryRes.reason);
        }

        // 4. 只有在 rawChartData 真的有货时才执行加工
        if (this.rawChartData && this.rawChartData.length > 0) {
          this.refreshProcessedData();
        } else {
          console.warn("⚠️ 无图表原始数据，跳过 refreshProcessedData");
        }

      } catch (err) {
        console.error("💥 InitAllData 严重崩溃:", err);
      } finally {
        this.loading = false;
        // 延迟解锁，防止 Vue 组件 watch 抖动重复触发
        setTimeout(() => { this.currentActiveId = null; }, 500);
      }
    },


    // async initAllData(id: string) {
    //   // 1. 核心鎖邏輯
    //   if (this.loading && this.currentActiveId === id) {
    //       console.warn(`[Store] Dataset ${id} is already loading, skipping...`);
    //       return;
    //   }

    //   this.loading = true;
    //   this.currentActiveId = id;
    //   this.clearAllStates();

    //   console.log("🚀 [Store] 開始全量加載數據...", id);

    //   try {
    //     // 2. 💡 修正處：統一調用方式。
    //     // getDatasetView 和 fetchPublications 返回的是數據，
    //     // 而 fetchSummary 是 action，會直接修改 state.summaryData。
    //     const results = await Promise.allSettled([
    //       DataviewService.getDatasetView(id),
    //       DataviewService.fetchPublications(id),
    //       this.fetchSummary(id) // 💡 調用內部的 action
    //     ]);

    //     // 3. 💡 數據賦值 (處理 Promise.allSettled 的返回)
    //     if (results[0].status === 'fulfilled') this.rawChartData = results[0].value;
    //     if (results[1].status === 'fulfilled') this.rows_pub = results[1].value;
        
    //     // 4. 💡 處理圖表數據
    //     this.refreshProcessedData();
    //   } catch (err) {
    //     console.error("InitAllData Error:", err);
    //   } finally {
    //     this.loading = false;
    //     // 5. 💡 請求結束後不立即清除，防止短時間內的抖動重複
    //     setTimeout(() => { this.currentActiveId = null; }, 500);
    //   }
    // },

    /**
     * 當用戶切換 Top 5/10/20 時，只需調用此方法
     */
    refreshProcessedData() {
      if (this.rawChartData && this.rawChartData.length > 0) {
        this.processedData = DataviewService.processRawData(this.rawChartData, this.top);
      }
    },

    async fetchSummary(id: string) {
      // 💡 直接調用 GraphQL Service
      const data = await DataviewService.getSummary(id);
      console.log("Store received summary:", data); // 💡 這裡一定要看到打印
      this.summaryData = data;
      return data; // 返回數據供 Promise.allSettled 使用
    },

    /**
     * 💡 热图专用加载 Action
     * 对应组件中的切换 (Base/Gap) 动作
     */
    async fetchHeatmapData(datasetId: string, base: string, isGap: boolean) {
      // if (!datasetId) return;
      
      this.loadingHeatmap = true;
      const mode = isGap ? 'gap' : 'nogap';

      try {
        // 💡 调用重构后的 GraphQL Service
        const data = await DataviewService.getHeatmap(datasetId, base, mode);
        // 💡 打印確認：這裡絕對不能是 0
        console.log("2. [Store] 接收到數據並寫入 State:", data.length);
        this.heatmapRawData = data;
      } finally {
        this.loadingHeatmap = false;
      }
    },

    async fetchTrnaSummary(spec: string, name: string) {
      this.loading = true;
      try {
        const data = await DataviewService.getTrnaEntryGQL(spec, name);
        if (data) {
          this.trnaSummary = data; // 这里存入的是 items[0] 对象
          console.log("✅ [Store] tRNA Summary 已更新");
        } else {
          console.error("❌ [Store] 未找到匹配条目");
        }
      } finally {
        this.loading = false;
      }
    },
              // 2. 存入格式化数组供表格展示使用
          // this.trnaStructure = [
          //   { title: "Sequence", value: data.sequence_db },
          //   { title: "Structure", value: data.structure },
          //   { title: "Alignment Sequence", value: data.sequence_alignment }
  
    async fetchTrnaStructure(spec: string, name: string) {
      this.loadingStructure = true;
      this.trnaRawStructure = null;
      try {
        const data = await DataviewService.getTrnaReferenceGQL(spec, name);

      // 🔍 排除点 2：检查 data 是否有值，字段名是否正确
        console.log("🛠️ [Check 2: Store Received]", data);

        if (data) {
          // 💡 注入解析后的序列数组
          data.parseSequence = parseModifiedSequence(data.modified_sequence);
          this.trnaRawStructure = data;
          console.log("✅ [Check 3: Final State Set]");

          // ];
        } else {
          console.warn("❌ [Check 2 Error]: Data is null or missing modified_sequence");
        }
      } finally {
        this.loadingStructure = false;
      }
    }
  }

});
