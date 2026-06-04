// src/config/schemas/menu.ts
import { z } from "zod";

// 定义递归接口
export interface MenuItem {
  id: string;
  name: string;
  path: string;
  icon?: string;
  children?: MenuItem[];
}

// 定义校验规则（供未来 Agent 生成的数据做校验）
export const MenuItemSchema: z.ZodType<MenuItem> = z.lazy(() =>
  z.object({
    id: z.string(),
    name: z.string(),
    path: z.string(),
    icon: z.string().optional(),
    children: z.array(MenuItemSchema).optional(),
  })
);