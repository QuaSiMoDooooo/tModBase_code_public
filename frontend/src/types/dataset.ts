/** 
 * 前端统一使用的展示模型 (Clean Model)
 * 供 CommonTable 和组件逻辑使用
 */
export interface DatasetRecord {
  Dataset: string;
  Species: string;
  Sample: string;
  Technology: string;
  Treatment: string;
  GSE: string;
  GSM: string;
  SRR: string;
  TechnologyClass: string;
  UnderConstruction: boolean;
}


/** 
 * 后端返回的原始数据结构 (Raw API Response)
 * 包含那些不规范的键名，方便 Transformer 清洗
 */
export interface RawDatasetItem {
  dataset: string;
  species: string;
  sample: string;
  technology: string;
  treatment: string;
  gse?: string;
  gsm?: string;
  SRR?: string;
  technology_class?: string;
  "under-construction?"?: boolean;
  "under_construction?"?: boolean;
}