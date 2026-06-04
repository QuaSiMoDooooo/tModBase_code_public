 // src/services/dataview.ts
import http from './config';
import { tracker } from "@/utils/tracker";
import type { RawEntityItem, ProcessedData } from '@/types/dataview';
import { gqlRequest } from './config';


const GET_DATASET_PUBLICATIONS = `
  query GetDatasetPubs($name: String!) {
    dataset_publications(name: $name) {
      ... on DatasetPublicationList {
        items {
          title
          author
          year
          journal
          volume
          issue
          doi
          accession
        }
      }
      ... on ErrorMessage {
        message
      }
    }
  }
`;



// src/services/dataview.ts 内部修改 Query
const DATASET_VIEW_QUERY = `
  query GetDatasetEntities($dataset: String!) {
    dataset_entities(dataset: $dataset) {
      ... on EntityList {
        total_count
        trace_id
        items {
          id
          name
          raw_name
          seq
          modified_sequence
          counts
          per_counts
          per_mismatch
          stop
          cov_ng
        }
      }
      ... on ErrorMessage { message code }
    }
  }
`;


const GET_DATASET_SUMMARY = `
  query GetSummary($name: String!) {
    dataset_summary(name: $name) {
      __typename
      ... on DatasetSummaryList {
        items {
          id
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
        }
      }
      ... on ErrorMessage { message }
    }
  }
`;


const GET_HEATMAP_DATA = `
  query GetHeatmap($dataset: String!, $base: String!, $gap: String!) {
    heatmap_data(dataset: $dataset, base: $base, gap: $gap) {
      __typename 
      ... on HeatmapDataList {
        total_count
        items {
          pos_index
          name
          value
        }
      }
      ... on ErrorMessage { message code }
    }
  }
`;

const GET_TRNA_ENTRY_QUERY = `
  query GetTrnaEntry($species: String!, $name: String!) {
    trna_entry(species: $species, name: $name) {
      ... on TrnaEntryList {
        items {
          __typename
          # 💡 只保留参考表里真实存在的字段
          ... on HG38Type { name raw_name sequence structure AA anticodon type species variants comment ID_db }
          ... on MM39Type { name raw_name sequence structure AA anticodon type species variants comment }
          ... on SCEType  { name raw_name db_name structure AA anticodon type species variants }
        }
      }
      ... on ErrorMessage { message }
    }
  }
`;

// src/services/dataview.ts

const GET_TRNA_REFERENCE_QUERY = `
  query GetTrnaRef($species: String!, $name: String!) {
    trna_reference(species: $species, name: $name) {
      ... on ReferenceDetailList {
        # 💡 核心修改: items 是 JSON 类型，后面不能跟大括号
        items 
        total_count
      }
      ... on ErrorMessage {
        message
      }
    }
  }
`;




export const DataviewService = {
  // src/services/dataview.ts

  async getDatasetView(datasetId: string) {
    try {
      // 💡 1. 核心對齊：Heatmap 能成功是因為用了波浪號，這裡必須保持一致
      const formattedId = datasetId.replace(/-/g, "~");
      console.log("📊 [Service] 正在請求餅圖數據，格式化後的 ID:", formattedId);

      const res: any = await gqlRequest({
        query: DATASET_VIEW_QUERY,
        variables: { dataset: formattedId } // 💡 確保變量名是 dataset，對應 Query 裡的 $dataset
      });

      // 💡 2. 核心對齊：解析路徑
      // 根據你的攔截器，res 可能已經是 response.data
      const gqlData = res.data?.data || res.data || res;
      
      // ⚠️ 注意：這裡必須找 dataset_entities 節點，而不是 heatmap_data
      const result = gqlData.dataset_entities;

      if (result) {
        if (result.__typename === 'ErrorMessage') {
          console.error("❌ [Service] 後端返回錯誤:", result.message);
          return [];
        }
        
        const items = result.items || [];
        console.log(`✅ [Service] 成功提取餅圖項: ${items.length} 條`);
        return items;
      }

      console.warn("⚠️ [Service] 未找到 dataset_entities 節點:", gqlData);
      return [];
    } catch (error) {
      console.error("💥 [Service] getDatasetView 嚴重錯誤:", error);
      return [];
    }
  },
  // async getDatasetView(datasetId: string) {
    
  //   try {
  //     // 💡 所有的 GraphQL 请求本质上都是对 /graphql 的 POST 
  //   //   const response: any = await http.post('/graphql', {
  //   //     query: DATASET_VIEW_QUERY,
  //   //     variables: { dataset: datasetId }
  //   //   });
      
  //     const response = await gqlRequest({
  //       query: DATASET_VIEW_QUERY,
  //       variables: { dataset: datasetId }
  //     });

  //     // 数据解析
  //     const result = response.data.dataset_entities;

  //     if (result.__typename === 'ErrorMessage') {
  //       throw new Error(result.message);
  //     }

  //     const cleanData = result.items || [];

  //     // 💡 埋点系统：在 Service 统一记录 GraphQL 查询性能，统一在config.ts了
  //     // tracker.trackEvent('gql_dataset_view_load', {
  //     //   datasetId,
  //     //   count: cleanData.length,
  //     //   duration: Date.now() - startTime,
  //     //   traceId: result.trace_id || (response as any).config?.metadata?.traceId // 后端透传回来的 ID
  //     // });

  //     return cleanData;
  //   } catch (error) {
  //     console.error("GraphQL Service Error:", error);
  //     throw error;
  //   }
  // },
  /**
   * 💡 數據加工廠：將原始數據轉化為組件直接可用的格式
   */
  processRawData(raw: RawEntityItem[], topN: number): ProcessedData {
    // 💡 诊断打印：看一眼 raw 里面的第一个对象长什么样
    console.log("🛠️ [Service] 开始加工原始数据，样本:", raw[0]);
    // 1. 處理表格行 (mt 優先排序)
    const processedRows = raw.map(item => ({
      name: item.raw_name,
      sequence: item.seq,
      mismatch: item.per_mismatch, // 💡 後端已對齊，無需 parse
      modomics: item.modified_sequence,
      stop: item.stop || [] // 💡 已是數組
    })).sort((a, b) => {
      const aIsMt = a.name.includes('mt');
      const bIsMt = b.name.includes('mt');
      if (aIsMt && !bIsMt) return 1;
      if (!aIsMt && bIsMt) return -1;
      return a.name.localeCompare(b.name);
    });

    // 2. 處理餅圖 (計算 Others)
    const sortedForPie = raw
      .map(item => ({ name: item.raw_name, value: item.per_counts || 0 }))
      .sort((a, b) => b.value - a.value);

    const pieTop = sortedForPie.slice(0, topN);
    const othersSum = sortedForPie.slice(topN).reduce((sum, e) => sum + e.value, 0);
    const processedPie = [
      ...pieTop,
      { name: "Others", value: othersSum, itemStyle: { color: '#C0C4CC' } }
    ];

    // 3. 處理堆疊圖 (基於 Pie 的 Top 名單)
    const topNames = pieTop.map(i => i.name);
    const processedStack = raw
      .filter(item => topNames.includes(item.raw_name))
      .map(item => ({
        name: item.raw_name,
        type: 'line',
        stack: 'Total',
        smooth: true,      // 💡 增加平滑度，更好看
        showSymbol: false, // 💡 性能优化：不显示圆点        
        areaStyle: { opacity: 0.2 }, // 💡 增加透明面积，符合现代科研图表审美
        // 💡 補上缺失的屬性，對齊類型要求
        emphasis: { 
          focus: 'series' 
        },
        // 💡 确保拿到的是数组，并处理可能存在的 null
        data: Array.isArray(item.cov_ng) ? item.cov_ng : [] 
      }))
      .sort((a, b) => topNames.indexOf(a.name) - topNames.indexOf(b.name));

    // 4. 選項列表
    const selectorOptions = raw.map(item => ({ value: item.raw_name, label: item.raw_name }));

    return {
      rows: processedRows,
      pie: processedPie,
      stack: processedStack,
      selector: selectorOptions
    };
  },
  async fetchPublications(datasetId: string) {

    try {
      const response = await gqlRequest({
        query: GET_DATASET_PUBLICATIONS,
        variables: { name: datasetId }
      });

      const result = response.data.dataset_publications;
      if (result.__typename === 'ErrorMessage') throw new Error(result.message);

      const items = result.items || [];

      // 💡 埋點：追蹤文獻加載性能 config里面了
      // tracker.trackEvent('gql_dataset_pub_load', {
      //   datasetId,
      //   count: items.length,
      //   duration: Date.now() - startTime
      // });

      return items;
    } catch (error) {
      console.error("Publication Fetch Error:", error);
      return [];
    }
  },
  // async getSummary(datasetId: string) {
  //   console.log("1. 🚀 Service 進入, ID:", datasetId);
  //   try {
  //     const res = await gqlRequest({
  //       query: GET_DATASET_SUMMARY,
  //       variables: { name: datasetId }
  //     });
      
  //     console.log("2. 📦 拿到原始 Response:", res);
      
  //     // 如果這裡打印出 errors，說明 Query 字段寫錯了
  //     if (res.data?.errors) {
  //       console.error("3. ❌ GraphQL Schema 報錯:", res.data.errors);
  //       return null;
  //     }

  //     const dataNode = res.data?.data || res.data || res;
  //     const result = dataNode.dataset_summary;

  //     if (result && result.__typename === 'DatasetSummaryList') {
  //       const item = result.items[0];
  //       console.log("4. ✅ 解析成功:", item);
  //       return item;
  //     }
  //     console.warn("5. ⚠️ 未匹配到數據或類型:", result);
  //     return null;
  //   } catch (err) {
  //     console.error("6. 💥 網絡或代碼崩潰:", err);
  //     return null;
  //   }
  // }
  async getSummary(datasetId: string) {
    try {
      const response: any = await gqlRequest({
        query: GET_DATASET_SUMMARY,
        variables: { name: datasetId }
      });
      
      const result = response.data?.dataset_summary || response.dataset_summary;
      if (result?.__typename === 'DatasetSummaryList') {
        // 摘要通常只有一條，取第一個
        return result.items[0] || null;
      }
      return null;
    } catch (error) {
      console.error("fetch summary error:", error);
      return null;
    }
  },

  async getHeatmap(datasetId: string, base: string, gapMode: string) {
    try {
      const formattedId = datasetId.replace(/-/g, "~");
      const res: any = await gqlRequest({
        query: GET_HEATMAP_DATA,
        variables: { dataset: formattedId, base, gap: gapMode }
      });
      console.log("🔍 [Service] 原始響應:", res);

      // 💡 關鍵：根據你的 Axios 攔截器，這裏可能需要兩層 .data
      const dataNode = res.data?.data || res.data || res;
      const result = dataNode.heatmap_data;

    if (result && (result.items || result.__typename === 'HeatmapDataList')) {
      const items = result.items || [];
      console.log("✅ [Service] 成功提取 items, 數量:", items.length);
      return items;
    }

      console.error("❌ [Service] 無法解析數據節點:", result);
      return [];
    } catch (error) {
      console.error("💥 [Service] 請求崩潰:", error);
      return [];
    }
  },


  async getTrnaEntryGQL(species: string, name: string) {
    try {
      const res: any = await gqlRequest({
        query: GET_TRNA_ENTRY_QUERY,
        variables: { species, name } // 变量名必须与 Query 中的 $species, $name 一致
      });

      const gqlPayload = res?.data?.data || res?.data || res;
      const result = gqlPayload?.trna_entry;

      // 💡 强力提取：只要 items 有数据，直接返回第一个
      const items = result?.items || [];
      if (items.length > 0) {
        console.log("✅ [Service] 成功提取数据对象:", items[0]);
        return items[0]; 
      }

      console.warn("⚠️ [Service] 未能从响应提取 items:", result);
      return null;
    } catch (error) {
      console.error("💥 [Service] getTrnaEntryGQL 崩溃:", error);
      return null;
    }
  },

  // async getTrnaReferenceGQL(species: string, name: string) {
  //   try {
  //     const res: any = await gqlRequest({
  //       query: GET_TRNA_REFERENCE_QUERY,
  //       variables: { species, name }
  //     });

  //     // 💡 1. 深度安全提取：兼容多种 Axios/GQL 返回结构
  //     const gqlPayload = res?.data?.data || res?.data || res;

  //     if (!gqlPayload) {
  //       console.warn("⚠️ [Service] trna_reference 响应体为空:", res);
  //       return null;
  //     }

  //     // 💡 2. 安全读取节点
  //     const result = gqlPayload.trna_reference;

  //     if (result?.__typename === 'ReferenceDetailList') {
  //       const items = result.items || [];
  //       if (items.length > 0) {
  //         console.log("✅ [Service] 成功提取 Structure 数据对象:", items[0].name);
  //         return items[0]; // 💡 返回数组第一个对象给 Store
  //       }
  //     }
      
  //     if (result?.__typename === 'ErrorMessage') {
  //       console.error("❌ [Service] 后端业务错误 (Structure):", result.message);
  //     }

  //     return null;
  //   } catch (error) {
  //     // 💡 这里会捕获你刚才看到的那个 TypeError，防止整个页面卡死
  //     console.error("💥 [Service] getTrnaReferenceGQL 严重解析错误:", error);
  //     return null;
  //   }
  // }
  async getTrnaReferenceGQL(species: string, name: string) {
    const res: any = await gqlRequest({ query: GET_TRNA_REFERENCE_QUERY, variables: { species, name } });
    // const gqlData = res?.data?.data || res?.data || res;
    // const items = gqlData?.trna_reference?.items || [];

    const gqlPayload = res?.data?.data || res?.data || res;
    const result = gqlPayload?.trna_reference;

    if (result?.items && result.items.length > 0) {
      // 💡 这里的 items[0] 已经是含有所有字段的 JSON 对象了
      console.log("✅ [Service] 成功提取 JSON 数据:", result.items[0].name);
      return result.items[0]; 
    }
    
    // 🔍 排除点 1：打印原始提取
    // console.log("🛠️ [Check 1: Service Output]", items[0]); 
    
    // return items[0] || null; // 必须返回对象，不能返回数组
  }

};


// 为什么这样改最符合你的架构构想？数据对齐 (Data Alignment)：由于后端 EntityType.from_model 已经把 per_mismatch 解析成了 number[][]，前端 Service 拿到的直接就是对象。你的 Store 里不需要再写 safeParse。埋点闭环 (Tracking)：后端 Resolver 记录一次查询耗时，前端 Service 记录一次网络耗时，通过 trace_id 关联，你可以一眼看出是 数据库查得慢 还是 网络传得慢。Store 保持纯净 (Clean Store)：Store 的 action 只需要调用这个 getDatasetView 并把结果存入 rawChartData。复杂的 GraphQL query 语句被屏蔽在 Service 内部。