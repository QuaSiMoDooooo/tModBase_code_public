<template>
  <div v-loading="store.loading" class="w-full">
    <div class="space-y-6">
      <div class="rounded-xl border border-border bg-white overflow-hidden">
        <div class="px-4 py-3 border-b border-border text-sm font-bold text-slate-700">Cancers</div>
        <div ref="chartRef1" class="w-full h-[520px]" />
      </div>

      <div class="rounded-xl border border-border bg-white overflow-hidden">
        <div class="px-4 py-3 border-b border-border text-sm font-bold text-slate-700">Samples</div>
        <div ref="chartRef2" class="w-full h-[520px]" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { nextTick, onMounted, onUnmounted, ref, shallowRef, watch } from "vue";
import * as echarts from "echarts";
import { TCGA_ABBR, TCGA_PROJECTS } from "@/services/trnaExpressionService";
import { useEnzExpressionStore } from "@/stores/enzExpressionStore";

const props = defineProps<{ name: string }>();

const store = useEnzExpressionStore();

const chartRef1 = ref<HTMLElement | null>(null);
const chartRef2 = ref<HTMLElement | null>(null);
const chart1 = shallowRef<echarts.ECharts | null>(null);
const chart2 = shallowRef<echarts.ECharts | null>(null);

const getOptionsCancers = () => {
  return {
    tooltip: {
      trigger: "axis",
      formatter: (params: any[]) => {
        const abbr = params?.[0]?.name || "";
        const full = (TCGA_ABBR as any)[abbr] || "";
        let res = `${abbr}${full ? ` (${full})` : ""}<br/>`;
        params.forEach((it) => {
          res += `${it.marker} ${it.seriesName}: ${Number(it.value).toFixed(4)}<br/>`;
        });
        return res;
      },
    },
    legend: { orient: "vertical", right: 10, top: "center" },
    grid: { right: "15%", left: "10%", top: 50, bottom: 80 },
    xAxis: { type: "category", axisLabel: { interval: 0, rotate: 45 }, data: TCGA_PROJECTS },
    yAxis: { type: "value", name: "expression value" },
    series: store.cancerSeries,
  };
};

const getOptionsSamples = () => {
  return {
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter: (params: any[]) => {
        const d = params?.[0]?.data || {};
        const color = d.sample === "tumor" ? "#FF6A3D" : "#6688CC";
        return `
          <div style="font-weight:bold; margin-bottom:4px;">${String(d.name || "")}</div>
          <span style="display:inline-block;margin-right:5px;border-radius:10px;width:10px;height:10px;background-color:${color};"></span>
          Type: <b>${String(d.sample || "")}</b><br/>
          Expression: <b>${Number(d.expression || 0).toFixed(4)}</b>
        `;
      },
    },
    visualMap: {
      top: 50,
      right: 8,
      type: "piecewise",
      dimension: 2,
      categories: ["normal", "tumor"],
      inRange: { color: ["#6688CC", "#FF6A3D"] },
    },
    dataset: {
      source: store.sampleSource || [],
      dimensions: ["name", "expression", "sample"],
    },
    dataZoom: [{ type: "slider", start: 0, end: 20 }],
    xAxis: { type: "category", axisLabel: { interval: 0, rotate: 45 } },
    yAxis: { type: "value", name: "expression value" },
    series: { type: "bar", encode: { x: "name", y: "expression" } },
    grid: { top: 70, bottom: 140, left: 60, right: 60 },
  };
};

const renderChart1 = async () => {
  if (!chartRef1.value) return;
  if (!chart1.value) {
    chart1.value = echarts.init(chartRef1.value);
    chart1.value.on("mouseover", (params: any) => {
      if (params?.name) store.updateSampleData(String(params.name));
    });
  }
  if (store.cancerSeries.length > 0) {
    chart1.value.setOption(getOptionsCancers(), true);
    nextTick(() => chart1.value?.resize());
  } else {
    chart1.value.clear();
  }
};

const renderChart2 = async () => {
  if (!chartRef2.value) return;
  if (!chart2.value) {
    chart2.value = echarts.init(chartRef2.value);
  }
  chart2.value.setOption(getOptionsSamples(), { notMerge: true });
};

const renderAll = async () => {
  await nextTick();
  await renderChart1();
  await renderChart2();
};

const handleResize = () => {
  chart1.value?.resize();
  chart2.value?.resize();
};

onMounted(async () => {
  window.addEventListener("resize", handleResize);
  if (props.name) {
    await store.fetch(props.name);
  }
  await renderAll();
});

onUnmounted(() => {
  window.removeEventListener("resize", handleResize);
  chart1.value?.dispose();
  chart2.value?.dispose();
  chart1.value = null;
  chart2.value = null;
});

watch(
  () => props.name,
  async (v) => {
    const name = String(v || "").trim();
    if (!name) return;
    await store.fetch(name);
    await renderAll();
  }
);

watch(
  () => store.loading,
  async (val) => {
    if (!val) await renderAll();
  }
);

watch(
  () => [store.cancerSeries, store.sampleSource],
  async () => {
    if (!store.loading) await renderAll();
  },
  { deep: true }
);
</script>

