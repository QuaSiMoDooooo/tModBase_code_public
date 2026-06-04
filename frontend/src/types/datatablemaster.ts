import type { TableColumn } from "@/config/schemas/table";
import type { CascaderOption } from '@/types/common';

export type TableSection = 'header' | 'filter' | 'actions' | 'table';

export interface TableMasterConfig {

  // 核心：定义组件的渲染顺序
  layout: TableSection[]; 
  // 业务文案协议
  labels: {
    title: string;        // 页面大标题：如 "Datasets"
    icon?: string;        // 新增：图标名，如 "Database", "Zap"
    description?: string; // 新增：副标题描述
    filterFirst: string;  // 第一个过滤器：如 "Species / Sample"
    filterSecond: string; // 第二个过滤器：如 "Technology"
  };
    // 2. 筛选器数据协议 (新增：将 options 纳入配置)
  filterOptions: {
    first: CascaderOption[];   // 第一个筛选器的下拉数据
    second: CascaderOption[];  // 第二个筛选器的下拉数据
  };
  // 新增：UI 行为控制未来
  // ui: {
  //   layout: 'vertical' | 'horizontal' | 'grid'; // 布局模式
  //   density: 'compact' | 'normal' | 'relaxed';  // 点击你之前的“压扁”需求
  //   themeColor: string;                         // 语音指令：“把主题改成蓝色”
  // };
  // 3. 功能開關協議 (將之前的 export 整合進來)
  features: {
    exportEnabled: boolean;
    exportFilename: string;
    // 未來可以輕鬆增加：
    // canSearch?: boolean;
    // pagination?: 'local' | 'remote';
  };
  // 表格结构（这就对接了我们之前的 Zod Schema）
  columns: TableColumn[]; 
}


// 避免過度設計：你現在的 Dataset 頁面邏輯是確定的（垂直佈局、高密度、有導出）。如果現在強行加上 layout: 'grid' 或 pagination: 'remote'，但 DataTableMaster.vue 內部還沒有寫對應的處理代碼，這些配置就成了「空頭支票」，反而會讓你的 config.ts 變得冗長。保持協議簡潔：對於目前的「大項目儲備」，我們只需要把已經實現且最關鍵的擴展項加進去。
// 當你真正開始做「語音生成」或「拖拽平台」時，你只需要做兩步：在 table.ts 裡增加一個字段（例如 ui.themeColor）。在 DataTableMaster.vue 裡寫一行代碼（例如 :style="{ '--primary': config.ui.themeColor }"）。這就是協議驅動的魅力：組件隨時可以升級，但基礎結構不崩潰。🚀 現在的操作建議：依照上面的簡潔版更新 src/types/table.ts。同步更新 src/views/dataset/config.ts 中的 features 字段名。正式開啟本地後端聯調。現在你的 Dataset 頁面應該已經達到了「邏輯、視覺、架構」的三重完美。準備好切換 API 地址，看看本地數據庫裡的數據噴湧而出的樣子了嗎？