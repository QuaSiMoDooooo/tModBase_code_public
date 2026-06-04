<template>
  <div class="p-6 bg-background min-h-screen space-y-6" v-loading="store.loading">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h1 class="text-2xl font-black tracking-tight text-foreground" style="color: #182978">Modification to Disease</h1>
        </div>
        <div class="flex items-center gap-2">
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="handleExport(false)"
          >
            Download all
          </button>
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-emerald-600 text-white text-sm font-bold hover:opacity-95"
            @click="handleExport(true)"
          >
            Download filtered
          </button>
        </div>
      </div>
    </header>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="p-6">
        <div class="rounded-xl border border-border overflow-hidden">
          <vxe-table
            ref="xTable"
            border
            :row-config="{ isHover: true }"
            :loading="store.loading"
            :tree-config="{ childrenField: 'children', transform: false, expandAll: true }"
            :data="store.tableData"
          >
            <vxe-column field="label" title="Category" tree-node width="220" />
            <vxe-column field="disease" title="Disease" />
            <vxe-column field="gene" title="Gene" />

            <vxe-column field="mod" title="RNA Modification">
              <template #default="{ row }">
                <span v-html="row.mod_html || ''"></span>
              </template>
            </vxe-column>

            <vxe-column field="Mechanism" title="Mechanism">
              <template #default="{ row }">
                <span
                  v-if="row.comments"
                  class="inline-flex items-center gap-1 text-primary font-medium border-b border-dashed border-primary cursor-help"
                  :title="row.comments"
                >
                  {{ row.Mechanism }}
                  <Info class="w-3 h-3" />
                </span>
                <span v-else class="text-foreground">{{ row.Mechanism }}</span>
              </template>
            </vxe-column>

            <vxe-column field="pmid" width="240">
              <template #header>
                <div class="leading-snug py-2">
                  <div class="font-bold text-[15px] mb-2">PMID</div>
                  <div class="flex flex-col gap-1.5">
                    <div class="text-[15px] font-semibold whitespace-nowrap" style="color: #6688cc">● Review</div>
                    <div class="text-[15px] font-semibold whitespace-nowrap" style="color: #ff6a3d">● Primary Research</div>
                    <div class="text-[15px] font-semibold whitespace-nowrap" style="color: #5daa68">● Case Report</div>
                  </div>
                </div>
              </template>
              <template #default="{ row }">
                <div class="space-y-1">
                  <button
                    v-for="(item, index) in row._pmidList || []"
                    :key="index"
                    type="button"
                    class="inline-flex items-center rounded-md px-2 py-1 text-[13px] font-bold text-white cursor-pointer"
                    :style="{ backgroundColor: getBadgeColor(item.source) }"
                    @click="toPub(item.id)"
                  >
                    {{ item.id }}
                  </button>
                </div>
              </template>
            </vxe-column>
          </vxe-table>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { nextTick, onMounted, ref } from "vue";
import { Info } from "lucide-vue-next";
import { useModToDiseaseStore } from "@/stores/modToDiseaseStore";
import { ModToDiseaseService } from "@/services/modToDiseaseService";

const store = useModToDiseaseStore();
const xTable = ref<any>(null);

const getBadgeColor = (source: string) => {
  const colors: Record<string, string> = {
    r: "#6688CC",
    pr: "#FF6A3D",
    cr: "#5DAA68",
  };
  return colors[source] || "#6688CC";
};

const toPub = (id: string) => ModToDiseaseService.toPub(id);

const handleExport = (onlyFiltered: boolean) => {
  let data: any[] = [];
  if (onlyFiltered) {
    const after = xTable.value?.getAfterFullData?.() || [];
    data = after.filter((row: any) => !row.children);
  } else {
    data = (store.tableData || []).flatMap((g: any) => g.children || []);
  }
  ModToDiseaseService.downloadCSV(data, "tmodbase_disease.csv");
};

onMounted(async () => {
  await store.fetchDiseaseData();
  await nextTick();
  xTable.value?.setAllTreeExpand?.(true);
});
</script>
