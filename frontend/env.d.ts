declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<{}, {}, any>
  export default component
}


// 增加环境变量的类型提示 (低代码必备)
interface ImportMetaEnv {
  readonly VITE_API_TARGET: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}


// 1. 告诉 TS，d3v3 是一个合法的模块
declare module 'd3v3' {
  const d3: any;
  export default d3;
  export * from 'd3'; // 这一行能让它继承 d3 的基础结构
}

// 2. 告诉 TS，@/fornac/fornac.js 也是合法的
declare module '@/fornac/fornac.js' {
  // 这里定义 fornac 导出的类，方便你在组件里点出方法
  export class FornaContainer {
    constructor(container: any, options: any);
    addRNA(structure: string, options: any): void;
    setSize(width: number, height: number): void;
    displayNumbering(show: boolean): void;
    addCustomColorsText(colorStr: string): void;
  }
}

// 告诉 TS 这个插件是存在的
declare module 'vite-plugin-externals' {
  const viteExternalsPlugin: (options: Record<string, any>) => any;
  export { viteExternalsPlugin };
}

declare module 'd3-v7' {
    export * from 'd3';
}