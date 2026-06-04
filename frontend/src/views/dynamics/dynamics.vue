<template>
  <div class="p-6 bg-background min-h-screen space-y-6">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <h1 class="text-2xl font-black tracking-tight text-foreground">Dynamics</h1>
      <p class="text-sm text-muted-foreground mt-1">LC-MS Methods & Dynamic Datasets</p>
    </header>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border flex items-center justify-between">
        <div class="space-y-0.5">
          <h2 class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">LC-MS Methods</h2>
          <div class="text-xs text-muted-foreground">GraphQL: all_lcms</div>
        </div>
        <button
          type="button"
          class="h-9 px-3 rounded-md bg-primary text-white text-sm font-semibold hover:opacity-95 disabled:opacity-50"
          :disabled="store.loadingLcms"
          @click="store.fetchLcms()"
        >
          Refresh
        </button>
      </div>

      <div class="p-6" v-loading="store.loadingLcms">
        <div class="overflow-auto rounded-xl border border-border">
          <table class="w-full text-sm">
            <thead class="bg-muted/50">
              <tr class="text-left text-xs font-black text-slate-600 uppercase tracking-wider">
                <th class="px-3 py-2">Species</th>
                <th class="px-3 py-2">Condition/Stress</th>
                <th class="px-3 py-2">Strain/Cell Line</th>
                <th class="px-3 py-2">Method</th>
                <th class="px-3 py-2">PMID</th>
                <th class="px-3 py-2">Change (tRNA mod)</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in store.lcmsRows" :key="row.index" class="border-t border-border hover:bg-muted/30">
                <td class="px-3 py-2 whitespace-nowrap">{{ row.species }}</td>
                <td class="px-3 py-2 min-w-[240px]">{{ row.condition_stress }}</td>
                <td class="px-3 py-2 min-w-[220px]">{{ row.strain_cell_line }}</td>
                <td class="px-3 py-2 min-w-[180px]">{{ row.method }}</td>
                <td class="px-3 py-2 min-w-[140px]">
                  <div class="flex flex-col gap-1">
                    <button
                      v-for="(id, idx) in splitSemicolon(row.pmid)"
                      :key="`${row.index}-${idx}-${id}`"
                      type="button"
                      class="inline-flex items-center gap-1 text-primary hover:underline text-left"
                      @click="openPubmed(id)"
                    >
                      <span>{{ id }}</span>
                      <span class="text-xs text-muted-foreground">↗</span>
                    </button>
                  </div>
                </td>
                <td class="px-3 py-2 min-w-[260px]">{{ row.change_trna_modification }}</td>
              </tr>
              <tr v-if="!store.loadingLcms && store.lcmsRows.length === 0">
                <td colspan="6" class="px-6 py-10 text-center text-sm text-muted-foreground">No data</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="mt-3 text-xs text-muted-foreground">
          Total: {{ store.lcmsTotalCount }} <span v-if="store.lcmsHasMore">· Has more</span>
        </div>
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border flex items-center justify-between">
        <div class="space-y-0.5">
          <h2 class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Dynamic Datasets</h2>
          <div class="text-xs text-muted-foreground">REST: get-dataset-entry (cleaned by DatasetService.getDatasetEntry)</div>
        </div>
        <button
          type="button"
          class="h-9 px-3 rounded-md bg-primary text-white text-sm font-semibold hover:opacity-95 disabled:opacity-50"
          :disabled="store.loadingDatasets"
          @click="store.fetchDatasets()"
        >
          Refresh
        </button>
      </div>

      <div class="p-6" v-loading="store.loadingDatasets">
        <vxe-table
          ref="xTree"
          border
          :data="store.datasetTreeVisible"
          :row-config="{ isHover: true, keyField: 'Dataset' }"
          :tree-config="{ childrenField: 'children', expandAll: true, expandRowKeys: store.expandedRowKeys }"
          :span-method="rowSpanMethod"
          @cell-click="handleCellClick"
          @toggle-tree-expand="handleToggleExpand"
          class="w-full"
        >
          <vxe-column field="Dataset" title="Dataset" tree-node>
            <template #default="{ row }">
              <div v-if="row.isHeader" class="w-full">
                <div class="flex items-center justify-between px-3 py-2">
                  <div class="font-black text-slate-800">{{ row.title }}</div>
                  <button
                    type="button"
                    class="h-8 px-3 rounded-md border border-border bg-muted/40 text-xs font-bold text-slate-700 hover:bg-muted/60"
                    @click.stop="toggleGroup(row.groupKey)"
                  >
                    {{ groupVisible(row.groupKey) ? 'Hide' : 'Show' }}
                  </button>
                </div>
                <Transition
                  enter-active-class="transition-all duration-300 ease-out"
                  enter-from-class="opacity-0 max-h-0"
                  enter-to-class="opacity-100 max-h-[600px]"
                  leave-active-class="transition-all duration-200 ease-in"
                  leave-from-class="opacity-100 max-h-[600px]"
                  leave-to-class="opacity-0 max-h-0"
                >
                  <div v-if="groupVisible(row.groupKey)" class="px-3 pb-3" @click.stop>
                    <DatasetViewTissue :label="tissueLabel(row.groupKey)" />
                  </div>
                </Transition>
              </div>
              <span v-else class="font-mono font-semibold text-slate-900">{{ row.Dataset }}</span>
            </template>
          </vxe-column>

          <vxe-column field="Species" title="Species" width="220" />

          <vxe-column field="Sample" title="Sample" width="220">
            <template #default="{ row }">
              <div v-if="!row.isHeader" class="flex flex-col gap-1">
                <div v-for="s in splitSemicolon(row.Sample)" :key="s" class="text-xs text-slate-700">{{ s }}</div>
              </div>
            </template>
          </vxe-column>

          <vxe-column field="Technology" title="Technology" width="200" />

          <vxe-column field="Treatment" title="Treatment" min-width="260">
            <template #default="{ row }">
              <div v-if="!row.isHeader" class="flex flex-wrap gap-2">
                <span
                  v-for="t in splitSemicolon(row.Treatment)"
                  :key="t"
                  class="px-2 py-0.5 rounded-md text-xs font-bold border"
                  :class="treatmentBadgeClass(t)"
                >
                  {{ t }}
                </span>
              </div>
            </template>
          </vxe-column>

          <vxe-column field="GSE" title="GSE" width="160" />
        </vxe-table>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { useDynamicsStore } from "@/stores/dynamicsStore";
import DatasetViewTissue from "@/components/dataset/DatasetViewTissue.vue";

const store = useDynamicsStore();
const router = useRouter();
const xTree = ref<any>(null);

const rowSpanMethod = ({ row, columnIndex }: { row: any; columnIndex: number }) => {
  if (row?.isHeader) {
    if (columnIndex === 0) return { rowspan: 1, colspan: 6 };
    return { rowspan: 0, colspan: 0 };
  }
};

const splitSemicolon = (val: string) => {
  return String(val || "")
    .split(";")
    .map((s) => s.trim())
    .filter(Boolean);
};

const openPubmed = (id: string) => {
  const clean = String(id || "").trim();
  if (!clean) return;
  window.open(`https://pubmed.ncbi.nlm.nih.gov/${clean}`, "_blank");
};

const treatmentBadgeClass = (text: string) => {
  const t = String(text || "").trim();
  if (t === "untreated") return "bg-chart-2/10 text-chart-2 border-chart-2/30";
  if (t === "DM treated") return "bg-chart-7/15 text-chart-7 border-chart-7/40";
  return "bg-chart-1/10 text-chart-1 border-chart-1/30";
};

const groupVisible = (key: unknown) => {
  const map = store.showGroups as unknown as Record<string, boolean>;
  const k = String(key || "");
  return !!map[k];
};

const toggleGroup = (key: unknown) => {
  const map = store.showGroups as unknown as Record<string, boolean>;
  const k = String(key || "");
  if (!(k in map)) return;
  map[k] = !map[k];
};

const tissueLabel = (key: unknown) => {
  const k = String(key || "");
  if (k === "g2") return 2;
  if (k === "g3") return 3;
  return 1;
};

const handleCellClick = ({ row }: { row: any }) => {
  if (row?.isHeader) return;
  if (row?.UnderConstruction) {
    ElMessage.warning({ showClose: true, message: "Sorry, this dataset is under construction." });
    return;
  }
  router.push({ path: "/dataset-view", query: { dataset: row.Dataset } });
};

const handleToggleExpand = () => {
  const table = xTree.value as any;
  if (!table?.getTreeExpandRecords) return;
  const expandedRows = table.getTreeExpandRecords();
  store.expandedRowKeys = expandedRows.map((r: any) => r.Dataset);
};

onMounted(async () => {
  await store.fetchAll();
});
</script>
