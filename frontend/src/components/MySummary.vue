<!-- src/components/MySummary.vue -->
<script setup lang="ts">
import { ExternalLink, Link as LinkIcon } from 'lucide-vue-next';

export interface SummaryItem {
  label: string;
  value: any;
  type?: 'text' | 'array' | 'html' | 'link';
  linkType?: 'in' | 'out';
  url?: string | string[];
}

defineProps<{
  items: SummaryItem[];
  loading?: boolean;
}>();

const toRescue = (url: string | string[]) => {
  const targetUrl = Array.isArray(url) ? url[0] : url;
  if (targetUrl) window.open(targetUrl, "_blank");
};
</script>

<template>
  <div :class="['relative rounded-md border border-slate-200 overflow-hidden', loading ? 'opacity-50' : 'opacity-100']">
    <div class="divide-y divide-slate-200">
      <div v-for="(item, index) in items" :key="index" class="flex flex-col sm:flex-row">
        <!-- Label -->
        <div class="w-full sm:w-44 flex-shrink-0 bg-slate-50/50 px-4 py-3 text-xs font-bold text-slate-500 border-b sm:border-b-0 sm:border-r border-slate-200 capitalize tracking-widest flex items-center">
          {{ item.label }}
        </div>

        <!-- Content -->
        <div class="flex-1 px-4 py-3 text-sm text-slate-700">
          <div v-if="item.type === 'html'" class="prose-sm" v-html="item.value"></div>
          
          <div v-else-if="item.type === 'array'" class="flex flex-wrap gap-2">
            <span v-for="(v, i) in item.value" :key="i" class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-50 text-blue-700 border border-blue-100">
              {{ v }}
            </span>
          </div>

          <div v-else-if="item.type === 'link'" class="flex flex-wrap gap-3">
             <template v-if="item.linkType === 'out'">
                <button v-for="(url, idx) in (Array.isArray(item.url) ? item.url : [item.url])" :key="idx"
                  @click="toRescue(url as string)"
                  class="flex items-center text-blue-600 hover:underline gap-1 font-medium">
                  {{ Array.isArray(item.value) ? item.value[idx] : item.value }}
                  <ExternalLink class="w-3 h-3" />
                </button>
             </template>
             <template v-else>
                <router-link v-for="(url, idx) in (Array.isArray(item.url) ? item.url : [item.url])" :key="idx"
                  :to="url as string"
                  class="flex items-center text-indigo-600 hover:underline gap-1 font-medium">
                  {{ Array.isArray(item.value) ? item.value[idx] : item.value }}
                  <LinkIcon class="w-3 h-3" />
                </router-link>
             </template>
          </div>

          <div v-else class="break-words leading-relaxed font-medium">
            {{ item.value || 'N/A' }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
