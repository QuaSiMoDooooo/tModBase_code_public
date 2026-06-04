import { tracker } from "@/utils/tracker";
import axios, { type AxiosInstance, type AxiosResponse, type InternalAxiosRequestConfig } from "axios";


// 簡單的 TraceID 生成器 (8位隨機碼)
// const generateTraceId = () => Math.random().toString(36).substring(2, 10).toUpperCase();



// 💡 修正：使用原生 API 替代 uuid 庫，減少依賴
const generateTraceId = () => {
    if (typeof crypto !== 'undefined' && crypto.randomUUID) {
        return crypto.randomUUID().split('-')[0].toUpperCase();
    }
    return Math.random().toString(36).substring(2, 10).toUpperCase();
};

// 2. 為什麼這樣改？環境對齊：你在 vite.config.ts 裡定義了 rewrite: (path) => path.replace(/^\/api/, '')。
// 這意味著：前端請求 http://localhost:5173/api/get-dataset-publication
// Vite 代理會把它變成 http://127.0.0 發給 FastAPI。
// 靈活性：如果你未來生產環境的 API 不叫 /api（例如直接是 https://tmodbase.com），
// 你只需要在 .env.production 裡把 VITE_API_BASE_URL 改掉，代碼一行都不用動。
const http: AxiosInstance = axios.create({

// 💡 指向 /api/v1，這樣 service 裡只需要寫 '/get-dataset-entry'
    baseURL: import.meta.env.VITE_REST_BASE || '/api/v1',
    // baseURL: '/api', 
    timeout: 60000
});

// 1. 请求拦截器：标记开始时间
http.interceptors.request.use((config: InternalAxiosRequestConfig) => {
    // 💡 每次请求前，如果全局没有 ID，就生成一个。
    // 如果是并发请求（4个一起发），第一个会生成，后三个会复用它。
    if (!(window as any).currentPageTraceId) {
        (window as any).currentPageTraceId = `FE_${Math.random().toString(36).substring(2, 7).toUpperCase()}`;
    }


    const traceId = (window as any).currentPageTraceId;
    (config as any).metadata = { startTime: Date.now(), traceId };
    config.headers['X-Trace-Id'] = traceId;
  
    return config;
});

// 2. 响应拦截器：在一个拦截器里处理【耗时计算】、【埋点】和【数据剥离】
http.interceptors.response.use(
    (response: AxiosResponse) => {
        // --- A. 性能耗时计算 ---
        const metadata = (response.config as any).metadata;

        const duration = Date.now() - metadata.startTime;
        const traceId = (response.config as any).metadata.traceId;

        // --- B. 自动化性能埋点 ---
        tracker.trackEvent('api_performance', { 
            url: response.config.url, 
            duration: `${duration}ms`,
            traceId: traceId, 
            status: response.status
        });

        // --- C. 数据剥离 (核心修复) ---
        // 直接返回后端返回的 JSON 内容 { status: 'success', data: [...] }
        // 这样 Service 层拿到的就是这个对象
        return response.data;
    },
    (error) => {
        const metadata = error.config?.metadata;
        const traceId = metadata?.traceId || 'N/A';
        const duration = metadata ? Date.now() - metadata.startTime : 0;

        // 💡 錯誤埋點：這對調優非常重要
        tracker.trackEvent('api_error', {
            url: error.config?.url,
            traceId,
            duration: `${duration}ms`,
            message: error.message,
            code: error.response?.status || 'NETWORK_ERROR',
        });

        console.error(`[TraceID: ${traceId}] 網絡請求錯誤:`, error);
        return Promise.reject(error);
    }
);

export default http;

// services/config.ts 增加
export const gqlRequest = (data: { query: string; variables?: any }) => {
  return http.post('', data, { baseURL: import.meta.env.VITE_GQL_BASE || '/graphql' });
};
