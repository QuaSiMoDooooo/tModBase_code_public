// src/directives/track.ts
import type { Directive, DirectiveBinding } from 'vue';
import { tracker } from "@/utils/tracker";

interface TrackValue {
  event: string;      // 事件名称，如 'base_filter_change'
  [key: string]: any; // 其他自定义属性，如 base: 'A'
}

export const vTrack: Directive = {
  mounted(el: HTMLElement, binding: DirectiveBinding<TrackValue>) {
    // 💡 使用点击事件代理
    el.addEventListener('click', () => {
      const { event, ...metadata } = binding.value;
      
      // 自动补全上下文信息
      const payload = {
        ...metadata,
        traceId: (window as any).currentPageTraceId || 'N/A',
        path: window.location.pathname,
        timestamp: new Date().toISOString(),
        element_id: el.id || undefined,
        element_text: el.innerText?.substring(0, 20) // 记录按钮上的文字
      };

      console.log(`[Tracker] 触发埋点: ${event}`, payload);
      tracker.trackEvent(event, payload);
    });
  }
};


// 🚀 为什么要用 v-track？传统的埋点方式是“侵入式”的：你需要在每个按钮的 @click 逻辑里手动写 tracker.trackEvent(...)。这会导致业务代码和监控代码混在一起，后期极难维护。v-track 的设计方案：解耦：业务逻辑写在 @click，监控逻辑写在 v-track。自动化：利用 Vue 指令的生命周期，在元素挂载时自动绑定监听器。上下文感知：自动抓取当前页面的 TraceID、Path 和按钮位置。
