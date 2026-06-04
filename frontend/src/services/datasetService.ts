import { transformDatasetItem } from "@/utils/transformers";
import http from "./config";

export const DatasetService = {
  /**
   * 獲取數據集列表
   * 暫時以 REST 為主，結構處理放在這裡，保持 Store 乾淨
   */
  async getDatasetEntry() {
    // 請求返回的是後端原始 JSON: { status: 'success', data: [...] }
    const res: any = await http.get('/get-dataset-entry/');
    
    // 1. 根據目前後端 REST 的結構提取數據
    const rawData = res.data || []; 
    
    // 2. [埋點] 記錄數據獲取成功，帶上條數
    // tracker 會自動在內部處理 TraceID 的關聯（如果需要更深度的話）
    
    // 3. 清洗並返回數組
    return rawData.map(transformDatasetItem);
  },
    // 未來 GraphQL 接口可以單獨寫，或者等後端歸一化後再合併
  async getDatasetEntryGQL() {
    const query = `{ all_dataset_entries { items { dataset species ... } } }`;
    const res: any = await http.post('/graphql', { query });
    return res.data.all_dataset_entries.items.map(transformDatasetItem);
  },
  /** 
   * 获取 tRNA 结构信息
   * 这里的逻辑是“路径分发器”，非常适合以后做动态路由配置
   */
  getStructureInfo(spec: string, name: string) {
    const endpointMap: Record<string, string> = {
      'Homo sapiens': 'get-hg38',
      'Mus musculus': 'get-mm39',
      'Saccharomyces cerevisiae': 'get-sce-ref'
    };
    const endpoint = endpointMap[spec] || 'get-hg38';
    const formattedName = String(name).replace(/-/g, "_");
    return http.get(`/${endpoint}/${formattedName}/`);
  },

  /** 获取图表核心数据 */
  getTrnaViewChart(formattedName: string, formattedDataset: string) {
    return http.get(`/get-trna-view-chart/${formattedName}/${formattedDataset}/`);
  },

  // ... 其他方法同理，确保参数带上类型声明
};


// 1. 如何协调 GraphQL 与 RESTful？目前的策略应该是：“REST 负责高性能列表，GraphQL 负责精准复杂查询”。为了让业务层（Store/UI）无感知，我们把差异屏蔽在 Service 层。利用我们之前的 TableMasterConfig 协议，可以在 config.ts 里增加一个开关。