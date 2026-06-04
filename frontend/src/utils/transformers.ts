import type { DatasetRecord, RawDatasetItem } from "@/types/dataset";

/**
 * 转换数据集条目：将后端原始 JSON 转为前端统一模型
 * 这里解决了带问号字段、命名不规范等痛点
 */
// src/utils/transformers.ts
export const transformDatasetItem = (item: any): DatasetRecord => {
  return {
    Dataset: item.dataset || '-',
    Species: item.species || '-',
    Sample: item.sample || '-',
    Technology: item.technology || '-',
    Treatment: item.treatment || '-',
    GSE: item.gse || '-',
    GSM: item.gsm || '-',
    SRR: item.srr || '-', // 注意 JSON 裡是小寫 srr
    TechnologyClass: item.technology_class || '-',
    // ⚡️ 這裡修正：對應你 JSON 裡的 under_construction
    UnderConstruction: item.under_construction === 1 || !!item.under_construction
  };
};
