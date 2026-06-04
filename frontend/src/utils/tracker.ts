/**
 * 统一埋点服务：支持未来的低代码监控
 */
/**
 * 工业级埋点服务：支持低代码监控与用户行为分析
 */

import http from "@/services/config"

const genQuickId = () => Math.random().toString(36).substring(2, 7).toUpperCase();


// 建议将 TraceId 放在 payload 或 metadata 级，而将 session_id 和 url 提升为顶级字段
export const tracker = {

    /** 初始化/获取会话ID (浏览器关闭前不变) */
  initSession() {
    let id = sessionStorage.getItem('user_session');
    if (!id) {
      id = 'SESS_' + Math.random().toString(36).substring(2, 12).toUpperCase();
      sessionStorage.setItem('user_session', id);
    }
    return id;
  },
  /** 1. 通用事件追踪 (核心：处理下载、点击等) */
  async trackEvent(eventName: string, params: Record<string, any> = {}) {
    // 💡 核心改进：优先顺序如下：
    // 1. 手动传入的 traceId (优先级最高)
    // 2. 当前正在进行的页面级 ID (window.currentPageTraceId)
    // 3. 兜底生成一个 UI_ID (仅针对纯前端点击，无网络请求的动作)
    const traceId = params.traceId || 
                   (window as any).currentPageTraceId || 
                   `UI_${Math.random().toString(36).substring(2, 7).toUpperCase()}`;

    const logData = {
      event: eventName,
      timestamp: new Date().toISOString(),
      // 这里的 session_id 可以用来追踪同一个用户的连贯操作路径  // 1. 追踪用户：这名用户这一整天干了什么？
      session_id: sessionStorage.getItem('user_session') || this.initSession(),
      // 2. 追踪位置：这个动作在哪发生的？
      url: window.location.href,
      // 如果 params 裡沒傳 traceId，我們就標記為行為埋點
      traceId: traceId,
      payload: params,
    };

    // 开发环境染色打印
    console.log(
      `%c[Analytics] ${eventName}`, 
      "color: #10b981; font-weight: bold; background: #ecfdf5; padding: 2px 4px; border-radius: 4px", 
      logData
    );
    // 2. 💡 正式上报给后端
    // 我们直接调用之前定义的 REST 接口
    try {
      // 注意：这里使用 http 可能会触发拦截器导致循环埋点
      // 工业做法是使用原始的 fetch 或者在拦截器里排除 collect-log 接口
      fetch('/api/v1/collect-log/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(logData)
      }).catch(() => {}); 
    } catch (e) {
      // 埋点失败不影响业务
    }

    // 2. 異步上報給後端 (明天聯調的重點)
    // http.post('/api/v1/collect-log/', logData).catch(() => {});
  },
  /** 2. 增强：记录搜索路径 (用于训练 AI 预测用户兴趣) */
  trackFilter(page: string, criteria: any, resultsCount: number = 0) {
    this.trackEvent(`${page}_filter_action`, { 
      criteria, 
      results_count: resultsCount 
    });
  },

  /** 3. 增强：记录详情跳转 (用于构建知识图谱) */
  trackNavigation(from: string, to: string, entityId: string, context: any = {}) {
    this.trackEvent('navigation_jump', { 
      from, 
      to, 
      entity_id: entityId,
      ...context 
    });
  },
};
