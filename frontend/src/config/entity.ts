// 1. Zod 数据验证 (防守型编程)虽然 GraphQL 有类型，但后端传来的数组现在是字符串。Zod 的意义在于：在数据进入 Vue 组件之前，强制把它“洗”干净。

// src/config/entity.ts
import { z } from 'zod';

export const EntitySchema = z.object({
  id: z.number(),
  name: z.string(),
  // 💡 重点：由于后端目前传的是字符串，我们用 Zod 在前端自动解析它
  per_mismatch: z.string().transform((str) => {
    try {
      return JSON.parse(str.replace(/'/g, '"')) as number[][];
    } catch {
      return [] as number[][];
    }
  }),
});

export type Entity = z.infer<typeof EntitySchema>;
