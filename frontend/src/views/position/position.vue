<template>
  <div class="p-6 bg-background min-h-screen space-y-6" v-loading="store.loading">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h1 class="text-2xl font-black tracking-tight text-foreground">Position</h1>
          <p class="text-sm text-muted-foreground mt-1">Supporting evidence across datasets by position</p>
        </div>
        <div class="flex items-center gap-2">
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="store.downloadCSV(store.rows, 'position_data.csv')"
          >
            Download Whole
          </button>
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="store.downloadCSV(filteredRows, 'filtered_position.csv')"
          >
            Download Filtered
          </button>
        </div>
      </div>
    </header>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border">
        <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Quick Filter</div>
      </div>
      <div class="p-6 space-y-4">
        <div class="space-y-2">
          <div class="text-sm font-bold text-slate-700">Species</div>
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
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border">
        <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Position Table</div>
      </div>

      <div class="p-6 space-y-3">
        <div class="rounded-xl border border-border overflow-hidden">
          <vxe-table
            ref="xTable"
            border
            stripe
            height="680"
            :data="pagedRows"
            :row-config="{ isHover: true, keyField: 'name' }"
            @sort-change="onSortChange"
          >
            <vxe-column field="name" width="280">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <button
                    type="button"
                    class="w-fit text-left text-sm font-bold text-foreground hover:text-primary"
                    @click="toggleSort('name')"
                  >
                    Name
                  </button>
                  <input
                    v-model="searchForm.name"
                    class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
                    placeholder="Filter name (split by comma)..."
                  />
                </div>
              </template>
            </vxe-column>

            <vxe-column title="Supporting Evidence" min-width="420">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Supporting Evidence</div>
                  <input
                    class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm opacity-0 pointer-events-none"
                    tabindex="-1"
                  />
                </div>
              </template>
              <template #default="{ row }">
                <div class="flex flex-wrap gap-2 py-2" @mouseleave="hideTooltip">
                  <div
                    v-for="(item, idx) in row.datasets"
                    :key="`${row.name}-${idx}`"
                    class="h-3 w-5 rounded-sm border cursor-pointer transition-transform hover:scale-110 hover:border-red-400"
                    :class="item.isSignificant ? 'bg-[#001f5c] border-[#001f5c]' : 'bg-white border-border'"
                    @mouseenter="showTooltip($event, item)"
                    @click="goToDataset(item.id)"
                  />
                </div>
              </template>
            </vxe-column>

            <vxe-column field="nums" width="240">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <button
                    type="button"
                    class="w-fit text-left text-sm font-bold text-foreground hover:text-primary"
                    @click="toggleSort('nums')"
                  >
                    Evidence Datasets
                  </button>
                  <input
                    v-model="searchForm.ratio"
                    class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
                    placeholder="Filter nums (comma)..."
                  />
                </div>
              </template>
              <template #default="{ row }">
                <span class="font-mono text-sm text-foreground">{{ row.nums }} / {{ row.max }}</span>
              </template>
            </vxe-column>
          </vxe-table>
        </div>

        <vxe-pager v-model:current-page="page.curr" v-model:page-size="page.size" :total="filteredRows.length" />
      </div>
    </section>

    <div
      v-show="tooltip.visible"
      class="fixed z-[9999] w-[220px] rounded-md border border-border bg-white shadow-lg pointer-events-none"
      :style="{ left: `${tooltip.x}px`, top: `${tooltip.y}px`, transform: 'translate(-50%, -110%)' }"
    >
      <div class="p-3 space-y-2">
        <div class="text-xs text-muted-foreground border-b border-border pb-2">
          ID: <span class="font-mono text-foreground">{{ tooltip.data?.id }}</span>
        </div>
        <div v-for="(lab, i) in nucLabels" :key="lab" class="flex items-center gap-2">
          <div class="w-4 text-xs font-bold text-foreground">{{ lab }}</div>
          <div class="flex-1 h-2 rounded-full bg-muted overflow-hidden">
            <div
              class="h-full rounded-full"
              :style="{ width: `${Math.round(((tooltip.data?.values?.[i] || 0) * 100) * 10) / 10}%`, background: nucColors[i] }"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { usePositionStore } from "@/stores/positionStore";
import type { PositionDatasetEvidence, PositionSpecies } from "@/services/positionService";

const router = useRouter();
const store = usePositionStore();

const speciesList: PositionSpecies[] = ["Homo sapiens", "Mus musculus", "Saccharomyces cerevisiae"];

const searchForm = reactive({ name: "", ratio: "" });
const page = reactive({ curr: 1, size: 20 });

watch(
  () => [searchForm.name, searchForm.ratio],
  () => {
    page.curr = 1;
  }
);

const filteredRows = computed(() => {
  let data = store.rows.slice();
  const nameRaw = searchForm.name.trim().toLowerCase();
  const ratioRaw = searchForm.ratio.trim();
  if (nameRaw) {
    const terms = nameRaw
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
    data = data.filter((row) => terms.some((t) => String(row.name || "").toLowerCase().includes(t)));
  }
  if (ratioRaw) {
    const terms = ratioRaw
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
    data = data.filter((row) => terms.some((t) => String(row.nums).includes(t)));
  }
  return data;
});

const pagedRows = computed(() => {
  const start = (page.curr - 1) * page.size;
  return filteredRows.value.slice(start, start + page.size);
});

const xTable = ref<any>(null);
const toggleSort = (field: "name" | "nums") => {
  const col = xTable.value?.getColumnByField?.(field);
  const next = col?.order === "desc" ? "asc" : "desc";
  xTable.value?.sort?.(field, next);
};

const onSortChange = () => {
  page.curr = 1;
};

const onSpeciesChange = async (sp: PositionSpecies) => {
  if (store.selectedSpecies === sp) return;
  page.curr = 1;
  searchForm.name = "";
  searchForm.ratio = "";
  await store.loadData(sp);
};

const goToDataset = (id: string) => {
  router.push({ path: "/dataset-view", query: { dataset: id } });
};

const nucLabels = ["A", "C", "G", "T"] as const;
const nucColors = ["#5DAA68", "#6688CC", "#F4DB7D", "#FF6A3D"] as const;

const tooltip = reactive<{ visible: boolean; x: number; y: number; data: PositionDatasetEvidence | null }>({
  visible: false,
  x: 0,
  y: 0,
  data: null,
});

const showTooltip = (e: MouseEvent, item: PositionDatasetEvidence) => {
  const el = e.target as HTMLElement | null;
  const rect = el?.getBoundingClientRect?.();
  tooltip.data = item;
  tooltip.x = (rect?.left ?? e.clientX) + (rect?.width ?? 0) / 2;
  tooltip.y = (rect?.top ?? e.clientY) - 8;
  tooltip.visible = true;
};

const hideTooltip = () => {
  tooltip.visible = false;
};

onMounted(async () => {
  await store.loadData(store.selectedSpecies);
});
</script>
