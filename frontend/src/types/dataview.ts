// 原始數據項 (對應 GraphQL 的 items)
export interface RawEntityItem {
  id: number;
  name: string;
  raw_name: string;
  seq: string;
  modified_sequence: string;
  counts: number;
  per_counts: number;
  per_mismatch: number[][]; // 💡 對齊後端傳來的嵌套數組
  stop?: number[];
  cov_ng?: number[];
}

// 加工後的數據結構 (供 Store 使用)
export interface ProcessedData {
  rows: Array<{
    name: string;
    sequence: string;
    mismatch: number[][];
    modomics: string;
    stop?: number[];
  }>;
  pie: Array<{
    name: string;
    value: number;
    itemStyle?: { color: string };
  }>;
  stack: Array<{
    name: string;
    type: string;
    stack: string;
    data: number[];    
    // 💡 將這些設為可選 (?)，並放寬類型，增加靈活性
    smooth?: boolean;
    showSymbol?: boolean;
    areaStyle?: Record<string, any>; 
    emphasis?: Record<string, any>;
  }>;
  selector: Array<{ value: string; label: string }>;
}
