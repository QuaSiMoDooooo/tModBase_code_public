export type RenderType = 'text' | 'important' | 'tag' | 'list' | 'link';

export interface TableColumn {
  field: string;
  title: string;
  renderType?: RenderType; // 彻底改名，避开 vxe 内部命名
  width?: number | string;
  minWidth?: number | string;
  sortable?: boolean;
  order?: 'asc' | 'desc' | '';
}
