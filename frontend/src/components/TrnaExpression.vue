<template>
  <div class="w-full" v-loading="store.loading">
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div class="space-y-4">
        <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">tRNA Expression</div>

        <div class="flex items-start gap-4">
          <div class="w-[220px] shrink-0 text-sm font-bold text-slate-700 pt-1">tRNA selected:</div>
          <div class="w-[560px] max-w-full rounded-md border border-border bg-white overflow-hidden">
            <div class="grid grid-cols-3 border-b border-border bg-muted/20">
              <div class="px-3 py-2 text-xs font-black tracking-wider text-muted-foreground">Different AAs</div>
              <div class="px-3 py-2 text-xs font-black tracking-wider text-muted-foreground border-l border-border">
                Isoacceptors
              </div>
              <div class="px-3 py-2 text-xs font-black tracking-wider text-muted-foreground border-l border-border">
                Isodecoders
              </div>
            </div>
            <div class="grid grid-cols-3">
              <div class="max-h-[260px] overflow-auto">
                <button
                  v-for="aa in aaOptions"
                  :key="aa"
                  type="button"
                  class="w-full px-3 py-2 text-sm text-left hover:bg-muted/40"
                  :class="aa === selectedAA ? 'bg-muted/50 font-semibold text-[#409EFF]' : 'text-foreground'"
                  @click="selectAA(aa)"
                >
                  {{ aa }}
                </button>
              </div>
              <div class="max-h-[260px] overflow-auto border-l border-border">
                <button
                  v-for="iso in isoOptions"
                  :key="iso"
                  type="button"
                  class="w-full px-3 py-2 text-sm text-left hover:bg-muted/40"
                  :class="iso === selectedIso ? 'bg-muted/50 font-semibold text-[#409EFF]' : 'text-foreground'"
                  @click="selectIso(iso)"
                >
                  {{ iso }}
                </button>
                <div v-if="isoOptions.length === 0" class="px-3 py-6 text-sm text-muted-foreground">-</div>
              </div>
              <div class="max-h-[260px] overflow-auto border-l border-border">
                <button
                  v-for="t in trnaOptions"
                  :key="t"
                  type="button"
                  class="w-full px-3 py-2 text-sm text-left hover:bg-muted/40"
                  :class="t === store.selectedTrna ? 'bg-muted/50 font-semibold text-[#409EFF]' : 'text-foreground'"
                  @click="selectTrna(t)"
                >
                  {{ t }}
                </button>
                <div v-if="trnaOptions.length === 0" class="px-3 py-6 text-sm text-muted-foreground">-</div>
              </div>
            </div>
          </div>
        </div>

        <div class="flex items-center gap-4">
          <div class="w-[220px] shrink-0 text-sm font-bold text-slate-700">Normalization to Enzyme Exp:</div>
          <el-switch
            v-model="store.normalization"
            active-text="Yes"
            inactive-text="No"
            style="--el-switch-off-color: #9e9e9e;"
          />
        </div>

        <div class="flex items-start gap-4">
          <div class="w-[220px] shrink-0 text-sm font-bold text-slate-700 pt-1">Related Enzyme(s):</div>
          <div class="flex flex-wrap gap-2">
            <button
              v-for="e in store.relatedEnzymes"
              :key="e"
              type="button"
              class="h-9 px-3 rounded-md bg-[#409EFF] text-white text-sm font-bold hover:bg-[#66b1ff]"
              @click="openEnzyme(e)"
            >
              {{ e }}
            </button>
            <div v-if="store.relatedEnzymes.length === 0" class="text-sm text-muted-foreground pt-2">-</div>
          </div>
        </div>

        <div class="text-xs text-muted-foreground">
          GraphQL: trna_expression(name) + rmp_data(name)
        </div>
      </div>

      <div class="rounded-xl border border-border bg-white p-4">
        <div ref="chartRef" class="w-full h-[520px]" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import * as echarts from "echarts";
import { TCGA_ABBR, TCGA_PROJECTS, TrnaExpressionService } from "@/services/trnaExpressionService";
import { useTrnaExpressionStore } from "@/stores/trnaExpressionStore";
import { useTrnaEntryStore } from "@/stores/trnaEntryStore";

const store = useTrnaExpressionStore();
const entryStore = useTrnaEntryStore();

const chartRef = ref<HTMLElement | null>(null);
let chart: echarts.ECharts | null = null;

const presetList = TrnaExpressionService.getPresetTrnaList();

type TrnaIndex = Record<string, Record<string, string[]>>;

const parsePresetTrna = (name: string) => {
  const m = name.match(/^tRNA-([^-]+)-([^-]+)-(.+)$/);
  if (!m) return null;
  const aa = m[1];
  const anticodon = m[2];
  return { aa, iso: `${aa}-${anticodon}` };
};

const trnaIndex = computed<TrnaIndex>(() => {
  const idx: TrnaIndex = {};
  const rows = (entryStore.trnaRows || []) as Array<{ name?: string; AA?: string; anticodon?: string }>;
  if (rows.length > 0) {
    for (const r of rows) {
      const t = String(r?.name ?? "").trim();
      if (!t) continue;
      const aa = String(r?.AA ?? "").trim() || "Other";
      const ant = String(r?.anticodon ?? "").trim();
      const iso = ant ? `${aa}-${ant}` : "Other";
      idx[aa] ||= {};
      idx[aa][iso] ||= [];
      idx[aa][iso].push(t);
    }
  } else {
    for (const t of presetList) {
      const parsed = parsePresetTrna(t);
      const aa = parsed?.aa || "Other";
      const iso = parsed?.iso || "Other";
      idx[aa] ||= {};
      idx[aa][iso] ||= [];
      idx[aa][iso].push(t);
    }
  }
  for (const aa of Object.keys(idx)) {
    for (const iso of Object.keys(idx[aa])) {
      idx[aa][iso] = Array.from(new Set(idx[aa][iso])).sort((a, b) => a.localeCompare(b));
    }
  }
  return idx;
});

const selectedAA = ref<string>("");
const selectedIso = ref<string>("");

const aaOptions = computed(() => Object.keys(trnaIndex.value).sort((a, b) => a.localeCompare(b)));
const isoOptions = computed(() => {
  const aa = selectedAA.value;
  if (!aa) return [];
  return Object.keys(trnaIndex.value[aa] || {}).sort((a, b) => a.localeCompare(b));
});
const trnaOptions = computed(() => {
  const aa = selectedAA.value;
  const iso = selectedIso.value;
  if (!aa || !iso) return [];
  return trnaIndex.value[aa]?.[iso] || [];
});

const selectAA = (aa: string) => {
  selectedAA.value = aa;
  const nextIso = isoOptions.value[0] || "";
  selectedIso.value = nextIso;
  const firstTrna = nextIso ? trnaIndex.value[aa]?.[nextIso]?.[0] : "";
  if (firstTrna) store.selectedTrna = firstTrna;
};

const selectIso = (iso: string) => {
  selectedIso.value = iso;
  const aa = selectedAA.value;
  const firstTrna = aa ? trnaIndex.value[aa]?.[iso]?.[0] : "";
  if (firstTrna) store.selectedTrna = firstTrna;
};

const selectTrna = (t: string) => {
  store.selectedTrna = t;
};

const syncSelectionFromTrna = (name: string) => {
  const parsed = parsePresetTrna(name);
  if (parsed && trnaIndex.value[parsed.aa]?.[parsed.iso]) {
    selectedAA.value = parsed.aa;
    selectedIso.value = parsed.iso;
    return;
  }
  const fallbackAA = aaOptions.value[0] || "";
  selectedAA.value = fallbackAA;
  const fallbackIso = fallbackAA ? Object.keys(trnaIndex.value[fallbackAA] || {}).sort((a, b) => a.localeCompare(b))[0] || "" : "";
  selectedIso.value = fallbackIso;
};

const openEnzyme = (enzyme: string) => {
  const url = `#/enzyme-view?name=${encodeURIComponent(enzyme)}`;
  window.open(window.location.origin + window.location.pathname + url, "_blank");
};

const buildOption = () => {
  const series = store.seriesData || [];
  return {
    color: series.map((s) => s.color).filter(Boolean),
    tooltip: {
      trigger: "axis",
      formatter: (params: any) => {
        const pj = String(params?.[0]?.name || "");
        const title = TCGA_ABBR[pj] ? `${pj} (${TCGA_ABBR[pj]})` : pj;
        let res = `<b>${title}</b><br/>`;
        for (const p of params || []) {
          const v = Number(p?.value ?? 0);
          res += `${p?.marker || ""} ${String(p?.seriesName || "")}: ${Number.isFinite(v) ? v.toFixed(2) : v}<br/>`;
        }
        return res;
      },
    },
    grid: { left: "4%", right: "4%", bottom: "15%", top: "10%", containLabel: true },
    xAxis: { type: "category", data: TCGA_PROJECTS, axisLabel: { rotate: 45, interval: 0 } },
    yAxis: { type: "value" },
    legend: { data: series.map((s) => s.name), top: 0 },
    series: series.map((s) => ({ name: s.name, type: s.type, data: s.data, itemStyle: { color: s.color } })),
  };
};

const renderChart = () => {
  if (!chart) return;
  chart.setOption(buildOption(), true);
  chart.resize();
};

const handleResize = () => chart?.resize();

onMounted(async () => {
  if (chartRef.value) {
    chart = echarts.init(chartRef.value);
    chart.setOption(buildOption(), true);
  }
  window.addEventListener("resize", handleResize);
  syncSelectionFromTrna(store.selectedTrna);
  await store.updateChartData();
});

onUnmounted(() => {
  window.removeEventListener("resize", handleResize);
  chart?.dispose();
  chart = null;
});

watch(
  () => store.selectedTrna,
  (v) => {
    syncSelectionFromTrna(String(v || ""));
  }
);

watch(
  () => aaOptions.value.length,
  (len) => {
    if (len > 0 && !selectedAA.value) syncSelectionFromTrna(store.selectedTrna);
  }
);

watch(
  () => [store.selectedTrna, store.normalization],
  async () => {
    await store.updateChartData();
  }
);

watch(
  () => store.seriesData,
  () => {
    renderChart();
  },
  { deep: true }
);
</script>
