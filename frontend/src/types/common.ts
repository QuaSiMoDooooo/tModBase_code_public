// src/types/common.ts
export interface CascaderOption {
  value: string | number;
  label: string;
  children?: CascaderOption[];
}
