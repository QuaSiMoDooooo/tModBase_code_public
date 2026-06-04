// src/vxe.d.ts
declare module 'vxe-pc-ui' {
  const VxeUI: any
  export default VxeUI
}

declare module 'vxe-table' {
  // 这会让你在编写 CommonTable 时有 TS 的自动补全优势
  import { App } from 'vue'
  const VxeTable: {
    install: (app: App) => void
  }
  export default VxeTable
}

declare module 'xe-utils' {
  const XEUtils: any
  export default XEUtils
}
