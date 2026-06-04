<template>
  <div class="w-full" v-loading="store.loading">
    <div class="space-y-4">
      <div class="flex items-center justify-between gap-4">
        <div>
          <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">tRNA Differential Expression</div>
          <div v-if="store.lastTraceId" class="text-xs text-muted-foreground mt-1">
            Trace: <span class="font-mono">{{ store.lastTraceId }}</span>
          </div>
        </div>
        <select
          v-model="store.selectedProject"
          class="h-9 rounded-md border border-border bg-white px-3 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
          @change="store.fetchAllData()"
        >
          <option v-for="p in PROJECT_LIST" :key="p.abbr" :value="p.abbr">{{ p.abbr }} — {{ p.name }}</option>
        </select>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div class="rounded-xl border border-border bg-white overflow-hidden">
          <div class="px-4 py-3 border-b border-border text-sm font-bold text-slate-700">Table</div>
          <div class="p-4">
            <vxe-table border stripe height="420" :data="store.rows" :loading="store.loading" show-overflow>
              <vxe-column field="project" title="Project" sortable min-width="120" />
              <vxe-column field="name" title="Name" sortable min-width="220" />
              <vxe-column field="logFC" title="log Fold Change" sortable min-width="140" />
              <vxe-column field="p_value" title="P Value" min-width="120" />
              <vxe-column field="adj_p_value" title="adj P Value" min-width="140" />
            </vxe-table>
          </div>
        </div>

        <div class="rounded-xl border border-border bg-white overflow-hidden">
          <div class="px-4 py-3 border-b border-border text-sm font-bold text-slate-700">Volcano Plot</div>
          <div class="p-4">
            <div ref="chartRef" class="w-full h-[420px]" />
          </div>
        </div>
      </div>

      <div class="text-xs text-muted-foreground">GraphQL: trna_de_query(project)</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from "vue";
import * as echarts from "echarts";
import { PROJECT_LIST } from "@/services/trnaDeService";
import { useTrnaDeStore } from "@/stores/trnaDeStore";

const store = useTrnaDeStore();
const chartRef = ref<HTMLElement | null>(null);
let chart: echarts.ECharts | null = null;

const buildOption = () => {
  const data = store.chartData || [];
  return {
    tooltip: {
      formatter: (params: any) => {
        const d = params?.data || {};
        const val = d?.value || [0, 0];
        const x = Number(val?.[0] ?? 0);
        const y = Number(val?.[1] ?? 0);
        return `<b>tRNA:</b> ${String(d?.name || "").replaceAll("~", "-")}<br/><b>log2FC:</b> ${x.toFixed(
          2
        )}<br/><b>-log10P:</b> ${y.toFixed(2)}`;
      },
    },
    xAxis: { name: "log2 Fold Change", nameLocation: "center", nameGap: 28, min: -5, max: 5 },
    yAxis: { name: "-log10 P value", nameLocation: "center", nameGap: 32 },
    series: [
      {
        type: "scatter",
        data,
        symbolSize: 10,
        itemStyle: {
          color: (p: any) => {
            const v = p?.data?.value || [0, 0];
            const x = Number(v?.[0] ?? 0);
            const y = Number(v?.[1] ?? 0);
            if (y > 1.30103 && x > 1) return "#ff8181";
            if (y > 1.30103 && x < -1) return "#6688cc";
            return "#ffffff";
          },
          shadowBlur: 10,
          shadowColor: "#333",
        },
        markLine: {
          silent: true,
          lineStyle: { type: "dashed" },
          data: [{ xAxis: 1 }, { xAxis: -1 }, { yAxis: 1.30103 }],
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

const handleResize = () => chart?.resize();

onMounted(async () => {
  if (chartRef.value) {
    chart = echarts.init(chartRef.value);
    chart.setOption(buildOption(), true);
  }
  window.addEventListener("resize", handleResize);
  await store.fetchAllData();
});

onUnmounted(() => {
  window.removeEventListener("resize", handleResize);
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
</script>
