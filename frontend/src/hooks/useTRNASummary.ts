// src/hooks/useTRNASummary.ts
import { ref, computed } from 'vue';
import { useRoute } from 'vue-router';
import { useDataviewStore } from '@/stores/dataviewStore';
import type { SummaryItem } from '@/components/MySummary.vue';

export function useTRNASummary() {
  const route = useRoute();
  const store = useDataviewStore();

  // 💡 修正 1：在 queryParams 中补全 dataset 字段，解决模板报错
  const queryParams = computed(() => ({
    name: (route.query.name as string) || '',
    spec: (route.query.spec as string) || '',
    dataset: (route.query.dataset as string) || '' // 补齐这个字段
  }));


    // ... 前面逻辑保持不变
    const summaryItems = computed<SummaryItem[]>(() => {
        const data = store.trnaSummary;
        if (!data) return [];

        const spec = data.species || '';
        
        // 1. 处理 Variants 逻辑
        let var_arr: string[] = [];
        let var_urls: string[] = [];
        if (data.variants) {
            var_arr = data.variants.split(';').map((v: string) => v.trim()).filter((v: string) => v);
            const gtrnaMap: Record<string, string> = {
                'Homo sapiens': 'Hsapi38',
                'Mus musculus': 'Mmusc39',
                'Saccharomyces cerevisiae': 'Scere3'
            };
            const folder = gtrnaMap[spec];
            if (folder) {
                // 💡 修正字符串拼接语法: ${folder}
                var_urls = var_arr.map(v => `http://gtrnadb.ucsc.edu/genomes/eukaryota/${folder}/genes/${v}.html`);
            }
        }

        return [
            { label: "Name", value: data.raw_name || data.name || 'N/A' },
            { label: "Species", value: data.species || 'N/A' },
            { label: "Amino Acid", value: data.AA || 'N/A' },
            { label: "Anticodon", value: data.anticodon || 'N/A' },
            { label: "Type", value: data.type || 'N/A' },
            { label: "Comment", value: data.comment || 'N/A' },
            { 
                label: "Variants", 
                value: var_arr.length > 0 ? var_arr : 'N/A', 
                type: var_arr.length > 0 ? 'link' : 'text', 
                linkType: 'out', 
                url: var_urls 
            }
        ];
    });



  const initData = async () => {
    const { name, spec } = queryParams.value;
    if (name && spec) {
      await store.fetchTrnaSummary(spec, name);
    }
  };

  return {
    loading: computed(() => store.loading),
    summaryItems,
    queryParams,
    initData
  };
}
