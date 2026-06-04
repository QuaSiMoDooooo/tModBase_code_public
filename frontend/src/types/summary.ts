export interface SummaryItem {
  label: string;       // 对应原来的 title
  value: any;          // 显示的内容
  type?: 'text' | 'array' | 'html' | 'link'; 
  linkType?: 'in' | 'out';
  url?: string | string[];
}
