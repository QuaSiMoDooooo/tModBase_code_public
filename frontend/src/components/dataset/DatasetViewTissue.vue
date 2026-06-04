<template>
  <div class="w-full" v-loading="store.loading">
    <div class="flex flex-col gap-3 p-3 rounded-lg border border-border bg-background">
      <div class="flex flex-col lg:flex-row lg:items-center gap-3 lg:justify-between">
        <div class="inline-flex rounded-md border border-border bg-white overflow-hidden">
          <button
            v-for="b in bases"
            :key="b"
            type="button"
            class="px-3 h-9 text-xs font-black tracking-wide border-r last:border-r-0 border-border"
            :class="baseBtnClass(b)"
            @click="store.checkedBase = b"
          >
            {{ b }}
          </button>
        </div>

        <div ref="comboRoot" class="relative w-[280px] max-w-full">
          <button
            type="button"
            class="h-9 w-full rounded-md border border-border bg-white px-3 text-sm text-foreground flex items-center justify-between gap-2 hover:bg-muted/30"
            @click="toggleDropdown"
          >
            <span class="truncate text-left">{{ store.selectedTRNA }}</span>
            <ChevronDown class="w-4 h-4 text-muted-foreground shrink-0" />
          </button>

          <div
            v-if="dropdownOpen"
            class="absolute right-0 mt-2 w-full rounded-md border border-border bg-white shadow-lg z-50 overflow-hidden"
          >
            <div class="p-2 border-b border-border flex items-center gap-2">
              <Search class="w-4 h-4 text-muted-foreground" />
              <input
                v-model="trnaQuery"
                class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
                placeholder="Search tRNA..."
              />
            </div>
            <div class="max-h-[320px] overflow-auto">
              <button
                v-for="t in filteredTrnaList"
                :key="t"
                type="button"
                class="w-full px-3 py-2 text-sm text-left hover:bg-muted/40"
                :class="t === store.selectedTRNA ? 'bg-muted/50 font-semibold' : ''"
                @mousedown.prevent="selectTrna(t)"
              >
                {{ t }}
              </button>
              <div v-if="filteredTrnaList.length === 0" class="px-3 py-6 text-sm text-muted-foreground text-center">
                No results
              </div>
            </div>
          </div>
        </div>
      </div>

      <div ref="chartRef" class="w-full h-[500px]" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, shallowRef, watch } from "vue";
import * as echarts from "echarts";
import { useTissueStore } from "@/stores/tissueStore";
import { ChevronDown, Search } from "lucide-vue-next";

const props = defineProps<{ label: number }>();
const store = useTissueStore();

const chartRef = ref<HTMLElement | null>(null);
const chartInstance = shallowRef<echarts.ECharts | null>(null);
const comboRoot = ref<HTMLElement | null>(null);

const bases = ["Overall", "A", "C", "G", "T"] as const;
const yAxisData = Array.from({ length: 105 }, (_, i) => i + 1);

const dropdownOpen = ref(false);
const trnaQuery = ref("");
const lastValidTrna = ref<string>(store.selectedTRNA);

const filteredTrnaList = computed(() => {
  const q = trnaQuery.value.trim().toLowerCase();
  const list = Array.isArray(store.tRNAList) ? store.tRNAList : [];
  if (!q) return list.slice(0, 200);
  return list.filter((t) => String(t).toLowerCase().includes(q)).slice(0, 200);
});

const closeDropdown = () => {
  dropdownOpen.value = false;
  trnaQuery.value = "";
  const list = Array.isArray(store.tRNAList) ? store.tRNAList : [];
  if (store.selectedTRNA && !list.includes(store.selectedTRNA)) {
    store.selectedTRNA = lastValidTrna.value;
  }
};

const toggleDropdown = () => {
  dropdownOpen.value = !dropdownOpen.value;
  if (!dropdownOpen.value) closeDropdown();
};

const selectTrna = (t: string) => {
  store.selectedTRNA = t;
  lastValidTrna.value = t;
  closeDropdown();
};

const handleDocMouseDown = (e: MouseEvent) => {
  if (!dropdownOpen.value) return;
  const root = comboRoot.value;
  const target = e.target as Node | null;
  if (root && target && !root.contains(target)) closeDropdown();
};

const parseDatasetLabel = (value: string) => {
  const raw = String(value || "");
  try {
    const obj = JSON.parse(raw);
    return String(obj?.dataset || raw).replaceAll("~", "-");
  } catch {
    return raw.replaceAll("~", "-");
  }
};

const getOptions = () => ({
  grid: { left: 80, top: 50, right: 60, bottom: 130 },
  title: { text: "Dynamic changes in Mismatches", left: "center" },
  tooltip: {
    formatter: (params: any) => {
      const data = params?.data || [];
      const pos = data?.[1];
      const val = Number(data?.[2] ?? 0);
      return `position: ${pos}<br/>${params.marker}<span style="font-weight: 800">${val.toFixed(2)}</span>`;
    },
  },
  xAxis: {
    type: "category",
    data: [] as string[],
    axisLabel: {
      rotate: 45,
      interval: 0,
      margin: 20,
      formatter: (value: string) => parseDatasetLabel(value),
    },
  },
  yAxis: { type: "category", data: yAxisData },
  visualMap: {
    min: 0,
    max: 0.5,
    calculable: true,
    precision: 2,
    inRange: {
      color: ["#74add1", "#abd9e9", "#e0f3f8", "#ffffbf", "#fee090", "#fdae61", "#f46d43", "#d73027", "#a50026"],
    },
  },
  series: {
    type: "heatmap",
    data: [] as any[],
    emphasis: { itemStyle: { borderColor: "#333", borderWidth: 1 } },
    animation: false,
  },
});

const updateChart = async () => {
  if (!chartInstance.value) return;
  const { seriesData, xAxisData } = await store.getTissueData(props.label);
  chartInstance.value.setOption({
    xAxis: { data: xAxisData },
    series: { data: seriesData },
  });
};

const baseBtnClass = (b: (typeof bases)[number]) => {
  const active = store.checkedBase === b;
  if (b === "A") return active ? "bg-chart-1 text-white" : "bg-white text-foreground hover:bg-muted/40";
  if (b === "C") return active ? "bg-chart-2 text-white" : "bg-white text-foreground hover:bg-muted/40";
  if (b === "G") return active ? "bg-chart-6 text-slate-900" : "bg-white text-foreground hover:bg-muted/40";
  if (b === "T") return active ? "bg-chart-7 text-white" : "bg-white text-foreground hover:bg-muted/40";
  return active ? "bg-primary text-white" : "bg-white text-foreground hover:bg-muted/40";
};

let resizeObserver: ResizeObserver | null = null;

onMounted(async () => {
  document.addEventListener("mousedown", handleDocMouseDown);
  if (chartRef.value) {
    chartInstance.value = echarts.init(chartRef.value);
    chartInstance.value.setOption(getOptions());
    await updateChart();

    resizeObserver = new ResizeObserver(() => {
      chartInstance.value?.resize();
    });
    resizeObserver.observe(chartRef.value);
  }
});

watch(
  () => [store.checkedBase, store.selectedTRNA, props.label],
  async () => {
    await updateChart();
  }
);

onUnmounted(() => {
  document.removeEventListener("mousedown", handleDocMouseDown);
  if (resizeObserver) resizeObserver.disconnect();
  resizeObserver = null;
  chartInstance.value?.dispose();
  chartInstance.value = null;
});
</script>
