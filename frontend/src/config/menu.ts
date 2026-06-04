// 不建议这么写。需要放到两个constant, schemas里面。请参考：一些纪录.md文件

import { z } from "zod";

// 1. 先定义基础接口（TS 层面的递归定义）
export interface MenuItem {
  id: string;
  name: string;
  path: string;
  icon?: string;
  children?: MenuItem[]; // 关键：允许嵌套自身
}

// 定义菜单项 Schema
export const MenuItemSchema: z.ZodType<MenuItem> =  z.lazy( () => z.object({
    id: z.string(),
    name: z.string(),
    path: z.string(),
    icon: z.string().optional(), // 图标名，如 "LayoutDashboard"
    children: z.array(z.lazy( () => MenuItemSchema)).optional(),
}));

// 3. 模拟配置数据（现在会有完整的类型提示）
export const menuConfig: MenuItem[] = [
  { 
    id: "h1", 
    name: "Home", 
    path: "/home", 
    icon: "Home" 
  },
  { 
    id: "d1", 
    name: "Dataset", 
    path: "/dataset", 
    icon: "Database",
    children: [
      { id: "d1-1", name: "Sub-Item", path: "/dataset/sub" }
    ]
  },
];