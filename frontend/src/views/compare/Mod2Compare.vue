<template>
  <div class="p-6 bg-background min-h-screen space-y-6" v-loading="store.loading">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h1 class="text-2xl font-black tracking-tight text-foreground">Mod2Compare</h1>
          <p class="text-sm text-muted-foreground mt-1">Compare two datasets with intersection / union / A-B / B-A</p>
        </div>
        <div v-if="store.lastTraceId" class="text-xs text-muted-foreground">
          Trace: <span class="font-mono">{{ store.lastTraceId }}</span>
        </div>
      </div>
    </header>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border flex items-center justify-between">
        <div class="space-y-0.5">
          <h2 class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Chart Options</h2>
          <div class="text-xs text-muted-foreground">GraphQL: position_analysis_query</div>
        </div>
      </div>

      <div class="p-6 space-y-6">
        <div class="space-y-3">
          <div class="text-sm font-bold text-slate-700">1. Species Selection</div>
          <div class="flex flex-wrap gap-2">
            <button
              v-for="sp in speciesList"
              :key="sp"
              type="button"
              class="h-9 px-4 rounded-md border border-border text-sm font-bold"
              :class="store.selectedSpecies === sp ? 'bg-primary text-white' : 'bg-white text-foreground hover:bg-muted/30'"
              @click="onSpeciesChange(sp)"
            >
              {{ sp }}
            </button>
          </div>
        </div>

        <div class="space-y-3">
          <div class="flex items-center justify-between gap-4">
            <div class="text-sm font-bold text-slate-700">2. Select 2 Datasets</div>
            <div class="text-sm text-muted-foreground flex items-center gap-3">
              <span v-if="selectedCount">{{ selectedCount }} selected</span>
              <button
                v-if="selectedCount"
                type="button"
                class="text-primary font-bold hover:underline"
                @click="clearSelection"
              >
                Clear
              </button>
            </div>
          </div>

          <div class="rounded-xl border border-border overflow-hidden">
            <vxe-table
              ref="xTableTop"
              border
              auto-resize
              height="520"
              :data="store.datasetRows"
              :row-config="{ isHover: true }"
              :column-config="{ resizable: true }"
              show-overflow
              @checkbox-change="handleCheckboxChange"
              @checkbox-all="handleCheckboxAll"
            >
              <vxe-column type="checkbox" width="60" />
              <vxe-column field="Dataset" title="Dataset" sortable min-width="220" />
              <vxe-column field="Species" title="Species" min-width="160" />
              <vxe-column field="Sample" title="Sample" min-width="160" />
              <vxe-column field="Technology" title="Technology" min-width="160" />
              <vxe-column field="Treatment" title="Treatment" min-width="160" />
              <vxe-column field="GSE" title="GSE" min-width="140" />
            </vxe-table>
          </div>

          <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div class="rounded-xl border border-border p-4">
              <div class="flex items-center justify-between gap-4">
                <div>
                  <div class="text-sm font-bold text-slate-700">Custom CSV Compare</div>
                  <div class="text-xs text-muted-foreground mt-1">REST: /api/v1/analysis/upload-custom</div>
                </div>
                <button
                  type="button"
                  class="h-9 px-3 rounded-md border border-border bg-white text-foreground text-sm font-bold hover:bg-muted/30"
                  @click="downloadTemplate"
                >
                  Download Template CSV
                </button>
              </div>

              <div class="mt-4 flex flex-col sm:flex-row gap-3 sm:items-center">
                <input
                  ref="fileInputEl"
                  type="file"
                  accept=".csv,text/csv"
                  class="block w-full text-sm text-foreground file:mr-4 file:rounded-md file:border-0 file:bg-primary file:px-4 file:py-2 file:text-sm file:font-bold file:text-white hover:file:opacity-95"
                  @change="handleFileChange"
                />
                <button
                  v-if="store.uploadedFile"
                  type="button"
                  class="h-9 px-3 rounded-md border border-border bg-white text-foreground text-sm font-bold hover:bg-muted/30 shrink-0"
                  @click="clearUploaded"
                >
                  Clear Upload
                </button>
              </div>
              <div class="mt-2 text-xs text-muted-foreground">
                <span v-if="store.uploadedFile">Selected: <span class="font-mono">{{ store.uploadedFile.name }}</span></span>
                <span v-else>Upload a CSV containing columns: dataset, position_id, A, C, G, T, cov</span>
              </div>
            </div>

            <div class="rounded-xl border border-border p-4">
              <div class="text-sm font-bold text-slate-700">Current Compare Target</div>
              <div class="mt-2 text-xs text-muted-foreground">
                A: <span class="font-mono">{{ store.datasetA || '-' }}</span> · B: <span class="font-mono">{{ store.datasetB || '-' }}</span>
              </div>
              <div class="mt-3 text-xs text-muted-foreground">
                <span v-if="store.selectedCount === 2">Using 2 selected datasets</span>
                <span v-else-if="store.uploadedFile">Using uploaded CSV</span>
                <span v-else>Select 2 datasets or upload a CSV to enable compare</span>
              </div>
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-2">
            <button
              v-for="btn in modeButtons"
              :key="btn.mode"
              type="button"
              class="h-9 px-4 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95 disabled:opacity-50"
              :disabled="!store.canCompare"
              @click="triggerCompare(btn.mode)"
            >
              {{ btn.label }}
            </button>
          </div>
        </div>
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border flex items-center justify-between">
        <div class="space-y-0.5">
          <h2 class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Analysis Results</h2>
          <div class="text-xs text-muted-foreground">Table + Scatter</div>
        </div>
        <button
          type="button"
          class="h-9 px-3 rounded-md bg-primary text-white text-sm font-semibold hover:opacity-95 disabled:opacity-50"
          :disabled="store.resultRows.length === 0"
          @click="downloadFiltered"
        >
          Download Filtered
        </button>
      </div>

      <div class="p-6 space-y-6">
        <div class="flex items-center gap-3">
          <label class="text-sm font-bold text-slate-700">Filter Position ID</label>
          <input
            v-model="searchIdText"
            class="h-9 w-[320px] max-w-full rounded-md border border-border bg-white px-3 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
            placeholder="Type to filter..."
          />
          <div class="ml-auto text-sm text-muted-foreground">
            {{ filteredResultRows.length }} / {{ store.resultRows.length }}
          </div>
        </div>

        <div class="rounded-xl border border-border overflow-hidden">
          <vxe-table
            ref="xTableRes"
            border
            auto-resize
            height="520"
            :data="filteredResultRows"
            :row-config="{ isHover: true }"
            :column-config="{ resizable: true }"
            show-overflow
          >
            <vxe-column
              v-for="col in resColumns"
              :key="col.field"
              :field="col.field"
              :title="col.title"
              :min-width="col.minWidth"
              :fixed="col.field === 'position_id' ? 'left' : undefined"
            >
              <template #default="{ row }">
                <template v-if="col.field === 'resA_total' || col.field === 'resB_total'">
                  <button
                    type="button"
                    class="text-primary font-bold hover:underline"
                    @click="openTrnaView(row, col.field)"
                  >
                    {{ formatNumber(row[col.field]) }}
                  </button>
                </template>
                <template v-else>
                  {{ row[col.field] }}
                </template>
              </template>
            </vxe-column>
          </vxe-table>
        </div>

        <div class="flex justify-center">
          <div class="w-full max-w-[900px]">
            <div ref="chartEl" class="w-full h-[820px]" />
            <div v-if="store.chartData.length === 0" class="mt-4 text-center text-sm text-muted-foreground">No chart data</div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import * as echarts from "echarts";
import { CompareService, type CompareMode } from "@/services/compareService";
import { useCompareStore } from "@/stores/compareStore";

const store = useCompareStore();

const xTableTop = ref<any>(null);
const xTableRes = ref<any>(null);
const chartEl = ref<HTMLElement | null>(null);
let chart: echarts.ECharts | null = null;

const searchIdText = ref("");

const speciesList = ["Homo sapiens", "Mus musculus", "Saccharomyces cerevisiae"] as const;

const modeButtons: Array<{ mode: CompareMode; label: string }> = [
  { mode: "intersection", label: "Intersection" },
  { mode: "union", label: "Union" },
  { mode: "A-B", label: "A - B" },
  { mode: "B-A", label: "B - A" },
];

const resColumns = computed(() => CompareService.getResColumns(store.datasetA, store.datasetB));

const selectedCount = computed(() => store.selectedCount);

const filteredResultRows = computed(() => {
  const rows = store.resultRows || [];
  const s = searchIdText.value.trim().toLowerCase();
  if (!s) return rows;
  return rows.filter((r: any) => String(r?.position_id || "").toLowerCase().includes(s));
});

const formatNumber = (v: unknown) => {
  const n = Number(v);
  if (!Number.isFinite(n)) return String(v ?? "");
  return n.toFixed(4);
};

const clearSelection = () => {
  store.clearSelection();
  xTableTop.value?.clearCheckboxRow?.();
  xTableTop.value?.setAllCheckboxRow?.(false);
};

const limitSelectionToTwo = () => {
  const selected: any[] = xTableTop.value?.getCheckboxRecords?.() || [];
  if (selected.length <= 2) {
    store.setSelectedDatasets(selected);
    return;
  }
  const keep = selected.slice(0, 2);
  xTableTop.value?.setCheckboxRow?.(selected.slice(2), false);
  store.setSelectedDatasets(keep);
  ElMessage.warning({ showClose: true, message: "Only 2 datasets can be selected." });
};

const handleCheckboxChange = () => {
  limitSelectionToTwo();
};

const handleCheckboxAll = () => {
  limitSelectionToTwo();
};

const onSpeciesChange = async (sp: (typeof speciesList)[number]) => {
  store.selectedSpecies = sp;
  await store.loadDatasets();
  xTableTop.value?.clearCheckboxRow?.();
  xTableTop.value?.setAllCheckboxRow?.(false);
};

const templateRows = [
  {
    dataset: "hydro_HSA_HEK293T",
    position_id: "HSA-mt-tRNA-Asn-GTT-11-m2G",
    A: 1,
    C: 0,
    G: 0,
    T: 0,
    cov: 200,
  },
  {
    dataset: "DM_HSA_HEK293T",
    position_id: "HSA-mt-tRNA-Asn-GTT-11-m2G",
    A: 0,
    C: 1,
    G: 0,
    T: 0,
    cov: 200,
  },
];

const fileInputEl = ref<HTMLInputElement | null>(null);

const downloadTemplate = () => {
  CompareService.downloadCSV(templateRows as any[], "position_compare_template.csv");
};

const handleFileChange = (e: Event) => {
  const input = e.target as HTMLInputElement | null;
  const file = input?.files?.[0] || null;
  store.setUploadedFile(file);
};

const clearUploaded = () => {
  store.clearUploadedFile();
  if (fileInputEl.value) fileInputEl.value.value = "";
};

const triggerCompare = async (mode: CompareMode) => {
  try {
    if (!store.canCompare) {
      ElMessage.warning({ showClose: true, message: "Please select 2 datasets or upload a CSV first." });
      return;
    }
    await store.runCompare(mode);
  } catch (e) {
    ElMessage.error({ showClose: true, message: e instanceof Error ? e.message : String(e) });
  }
};

const extractTrnaName = (positionId: string) => {
  const raw = String(positionId || "");
  const match = raw.match(/(tRNA.*?-\d+)/);
  return match ? match[1] : raw;
};

const openTrnaView = (row: any, field: string) => {
  const posId = String(row?.position_id || "");
  const formattedName = extractTrnaName(posId);

  const dsA = store.datasetA;
  const dsB = store.datasetB;
  const dataset = field === "resA_total" ? dsA : dsB;
  const spec = store.selectedSpecies;

  const url = `#/trna-view?name=${encodeURIComponent(formattedName)}&spec=${encodeURIComponent(spec)}&dataset=${encodeURIComponent(dataset)}`;
  window.open(window.location.origin + window.location.pathname + url, "_blank");
};

const downloadFiltered = () => {
  CompareService.downloadCSV(filteredResultRows.value as any[], `mod2compare_${store.mode}.csv`);
};

const buildChartOption = () => {
  const dsA = store.datasetA || "DatasetA";
  const dsB = store.datasetB || "DatasetB";
  return {
    tooltip: {
      formatter: (params: any) => {
        const data = params?.data || {};
        const val = data?.value || [];
        const x = Number(val?.[0] ?? 0);
        const y = Number(val?.[1] ?? 0);
        return (
          "<b>tRNA: </b>" +
          String(data?.name || "") +
          "<br/>" +
          "<b>Dataset A Mismatch Rate: </b>" +
          x.toFixed(4) +
          "<br/>" +
          "<b>Dataset B Mismatch Rate: </b>" +
          y.toFixed(4)
        );
      },
    },
    xAxis: {
      min: 0,
      max: 1,
      interval: 0.2,
      name: dsA,
      nameLocation: "center",
      nameGap: 30,
      splitLine: { show: true, lineStyle: { color: "#eeeeee", type: "solid" } },
    },
    yAxis: {
      min: 0,
      max: 1,
      interval: 0.2,
      name: dsB,
      nameLocation: "center",
      nameGap: 35,
      splitLine: { show: true, lineStyle: { color: "#eeeeee", type: "solid" } },
    },
    series: [
      {
        type: "scatter",
        symbolSize: 12,
        data: store.chartData,
        itemStyle: { color: "#182978", opacity: 0.7 },
        markLine: {
          silent: true,
          animation: false,
          lineStyle: { type: "solid", color: "#666666", width: 1 },
          data: [[{ coord: [0, 0], symbol: "none" }, { coord: [1, 1], symbol: "none" }]],
        },
      },
    ],
  };
};

const renderChart = () => {
  if (!chart) return;
  chart.setOption(buildChartOption(), true);
  chart.resize();
};

const handleResize = () => {
  chart?.resize();
};

onMounted(async () => {
  await store.loadDatasets();
  if (chartEl.value) {
    chart = echarts.init(chartEl.value);
    chart.setOption(buildChartOption(), true);
  }
  window.addEventListener("resize", handleResize);
});

onUnmounted(() => {
  window.removeEventListener("resize", handleResize);
  chart?.dispose();
  chart = null;
});

watch(
  () => [store.chartData, store.datasetA, store.datasetB],
  () => {
    renderChart();
  },
  { deep: true }
);
</script>
