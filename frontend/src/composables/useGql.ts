
// 2. 统一响应适配器 (Composition API)不要在每个页面都写 GraphQL 请求。封装一个通用的 useGqlQuery，把 Trace ID 和 错误处理 统一掉。
// src/composables/useGql.ts
import { useQuery } from '@tanstack/vue-query';
import { gqlRequest } from '@/services/config';

export function useGql<T>(key: string, query: string, variables = {}) {
  return useQuery({
    queryKey: [key, variables],
    queryFn: async () => {
      const res = await gqlRequest({ query, variables });
      return (res as any)?.data as T;
    }
  });
}
