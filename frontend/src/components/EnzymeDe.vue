<template>
  <div class="w-full" v-loading="store.loading">
    <div class="space-y-4">
      <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Enzyme Differential Expression</div>
          <div class="text-xs text-muted-foreground mt-1">GraphQL: rmp_de_query(project)</div>
        </div>
        <select
          v-model="store.selectedProject"
          class="h-9 rounded-md border border-border bg-white px-3 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
          @change="onProjectChange"
        >
          <option v-for="p in store.projectList" :key="p.abbr" :value="p.abbr">{{ p.abbr }} — {{ p.name }}</option>
        </select>
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div class="rounded-xl border border-border bg-white overflow-hidden">
          <div class="px-4 py-3 border-b border-border text-sm font-bold text-slate-700">Table</div>
          <div class="p-4 space-y-3">
            <div class="rounded-lg border border-border overflow-hidden">
              <vxe-table
                ref="xTable"
                border
                stripe
                height="520"
                :data="store.displayRows"
                :loading="store.loading"
                show-overflow
                :row-config="{ isHover: true }"
                @cell-click="onRowClick"
              >
                <vxe-column field="project" title="Project" sortable min-width="120">
                  <template #header>
                    <div class="flex flex-col gap-2 py-2">
                      <div class="text-sm font-bold text-foreground">Project</div>
                      <input v-model="filterForm.project" class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm" />
                    </div>
                  </template>
                </vxe-column>
                <vxe-column field="name" title="Name" sortable min-width="140">
                  <template #header>
                    <div class="flex flex-col gap-2 py-2">
                      <div class="text-sm font-bold text-foreground">Name</div>
                      <input v-model="filterForm.name" class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm" />
                    </div>
                  </template>
                  <template #default="{ row }">
                    <span :class="row.name === store.selectedName ? 'text-primary font-bold' : 'text-foreground'">
                      {{ row.name }}
                    </span>
                  </template>
                </vxe-column>
                <vxe-column field="logFC" title="log Fold Change" sortable min-width="160">
                  <template #header>
                    <div class="flex flex-col gap-2 py-2">
                      <div class="text-sm font-bold text-foreground">log Fold Change</div>
                      <input v-model="filterForm.logFC" class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm" />
                    </div>
                  </template>
                </vxe-column>
                <vxe-column field="p_value" title="P Value" sortable min-width="140">
                  <template #header>
                    <div class="flex flex-col gap-2 py-2">
                      <div class="text-sm font-bold text-foreground">P Value</div>
                      <input v-model="filterForm.p_value" class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm" />
                    </div>
                  </template>
                </vxe-column>
                <vxe-column field="adj_p_value" title="adj P Value" sortable min-width="160">
                  <template #header>
                    <div class="flex flex-col gap-2 py-2">
                      <div class="text-sm font-bold text-foreground">adj P Value</div>
                      <input v-model="filterForm.adj_p_value" class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm" />
                    </div>
                  </template>
                </vxe-column>
              </vxe-table>
            </div>

            <vxe-pager
              :current-page="tablePage.currentPage"
              :page-size="tablePage.pageSize"
              :total="store.totalCount"
              @page-change="handlePageChange"
            />
          </div>
        </div>

        <div class="rounded-xl border border-border bg-white overflow-hidden">
          <div class="px-4 py-3 border-b border-border text-sm font-bold text-slate-700">Volcano Plot</div>
          <div class="p-4">
            <div ref="chartRef" class="w-full h-[620px]" />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { nextTick, onMounted, onUnmounted, reactive, ref, watch } from "vue";
import * as echarts from "echarts";
import { useEnzymeDeStore, type EnzymeDeFilters } from "@/stores/enzymeDeStore";

const store = useEnzymeDeStore();

const filterForm = reactive<EnzymeDeFilters>({
  project: "",
  name: "",
  logFC: "",
  p_value: "",
  adj_p_value: "",
});

const tablePage = reactive({ currentPage: 1, pageSize: 10 });
const xTable = ref<any>(null);

const debounce = <T extends (...args: any[]) => void>(fn: T, waitMs: number) => {
  let t: number | undefined;
  return (...args: Parameters<T>) => {
    if (t) window.clearTimeout(t);
    t = window.setTimeout(() => fn(...args), waitMs);
  };
};

const applyFilters = debounce(() => {
  store.applyFilter({ ...filterForm });
  tablePage.currentPage = 1;
}, 300);

watch(
  () => ({ ...filterForm }),
  () => applyFilters()
);

const handlePageChange = ({ currentPage, pageSize }: any) => {
  tablePage.currentPage = currentPage;
  tablePage.pageSize = pageSize;
  store.updateDisplayRows(currentPage, pageSize);
  syncTableSelection();
};

const onProjectChange = async () => {
  tablePage.currentPage = 1;
  await store.fetchProjectData();
  await nextTick();
  renderChart();
};

const chartRef = ref<HTMLElement | null>(null);
let chart: echarts.ECharts | null = null;

const getColor = (x: number, y: number) => {
  if (y > 1.30103 && x > 1) return "#ff8181";
  if (y > 1.30103 && x < -1) return "#6688cc";
  return "#ffffff";
};

const buildOption = () => {
  const selected = store.selectedName;
  const data = store.chartData || [];
  return {
    tooltip: {
      formatter: (params: any) => {
        const d = params?.data || {};
        const v = d?.value || [0, 0];
        const x = Number(v?.[0] ?? 0);
        const y = Number(v?.[1] ?? 0);
        return `<b>Name:</b> ${String(d?.name || "")}<br/><b>log2FC:</b> ${x.toFixed(2)}<br/><b>-log10P:</b> ${y.toFixed(2)}`;
      },
    },
    xAxis: { max: 5, min: -5, name: "log2 Fold Change", nameLocation: "center", nameGap: 28 },
    yAxis: { max: 10, name: "-log10 P value", nameLocation: "center", nameGap: 32 },
    series: [
      {
        type: "scatter",
        data: data.map((pt) => {
          const x = Number(pt.value[0] ?? 0);
          const y = Number(pt.value[1] ?? 0);
          const isSelected = selected && pt.name === selected;
          return {
            name: pt.name,
            value: pt.value,
            itemStyle: {
              color: isSelected ? "#001f5c" : getColor(x, y),
              shadowBlur: 10,
              shadowColor: "#333",
              borderColor: isSelected ? "#001f5c" : "#d1d5db",
              borderWidth: isSelected ? 1 : 0.5,
            },
          };
        }),
        symbolSize: (_: any, params: any) => (params?.data?.name === selected ? 14 : 10),
        markLine: {
          animation: false,
          data: [
            [{ coord: [1, 0] }, { coord: [1, 10] }],
            [{ coord: [-1, 0] }, { coord: [-1, 10] }],
            [{ coord: [-5, 1.30103] }, { coord: [5, 1.30103] }],
          ],
        },
      },
    ],
  };
};

const renderChart = () => {
  if (!chart) return;
  chart.setOption(buildOption(), true);
  chart.resize();
};

const findPointIndex = (name: string) => {
  const idx = store.chartData.findIndex((p) => p.name === name);
  return idx >= 0 ? idx : -1;
};

const showSelectedOnChart = (name: string) => {
  if (!chart) return;
  const idx = findPointIndex(name);
  if (idx < 0) return;
  chart.dispatchAction({ type: "showTip", seriesIndex: 0, dataIndex: idx });
};

const syncTableSelection = async () => {
  const name = store.selectedName;
  if (!name) return;
  const row = store.displayRows.find((r) => r.name === name);
  if (!row) return;
  await nextTick();
  xTable.value?.setCurrentRow?.(row);
};

const onRowClick = ({ row }: any) => {
  const name = String(row?.name ?? "").trim();
  if (!name) return;
  store.setSelectedName(name);
  renderChart();
  showSelectedOnChart(name);
};

const onChartClick = (params: any) => {
  const name = String(params?.data?.name ?? "").trim();
  if (!name) return;
  store.setSelectedName(name);
  renderChart();
  syncTableSelection();
};

const handleResize = () => chart?.resize();

onMounted(async () => {
  if (chartRef.value) {
    chart = echarts.init(chartRef.value);
    chart.on("click", onChartClick);
    chart.setOption(buildOption(), true);
  }
  window.addEventListener("resize", handleResize);
  await store.fetchProjectData();
  store.updateDisplayRows(tablePage.currentPage, tablePage.pageSize);
  renderChart();
});

onUnmounted(() => {
  window.removeEventListener("resize", handleResize);
  chart?.off("click", onChartClick);
  chart?.dispose();
  chart = null;
});

watch(
  () => store.chartData,
  () => {
    renderChart();
  },
  { deep: true }
);

watch(
  () => store.selectedName,
  (v) => {
    if (!v) return;
    renderChart();
    syncTableSelection();
    showSelectedOnChart(v);
  }
);
</script>
