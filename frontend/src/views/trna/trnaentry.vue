<template>
  <div class="p-6 bg-background min-h-screen space-y-6" v-loading="store.loading">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h1 class="text-2xl font-black tracking-tight text-foreground">tRNAs</h1>
          <p class="text-sm text-muted-foreground mt-1">Reference tRNA list and Modomics modification map</p>
        </div>
        <button
          type="button"
          class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
          @click="reload"
        >
          Refresh
        </button>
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
              :class="selectedSpecies === sp ? 'bg-primary text-white' : 'bg-white text-foreground hover:bg-muted/30'"
              @click="selectedSpecies = sp"
            >
              {{ sp }}
            </button>
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div class="space-y-2">
            <div class="text-sm font-bold text-slate-700">Amino Acid</div>
            <select
              v-model="selectedAminoAcid"
              class="h-9 w-full rounded-md border border-border bg-white px-3 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
            >
              <option value="">All</option>
              <option v-for="aa in AMINO_ACID_OPTIONS" :key="aa" :value="aa">{{ aa }}</option>
            </select>
          </div>
          <div class="space-y-2">
            <div class="text-sm font-bold text-slate-700">Anticodon</div>
            <select
              v-model="selectedAnticodon"
              class="h-9 w-full rounded-md border border-border bg-white px-3 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
            >
              <option value="">All</option>
              <option v-for="ant in ANTICODON_OPTIONS" :key="ant" :value="ant">{{ ant }}</option>
            </select>
          </div>
        </div>
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border flex items-center justify-between gap-4">
        <div>
          <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">tRNA List</div>
          <div class="text-xs text-muted-foreground mt-1">Click a row to open tRNA view</div>
        </div>
        <div class="flex items-center gap-2">
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="downloadAllTrna"
          >
            Download Whole
          </button>
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="downloadFilteredTrna"
          >
            Download Filtered
          </button>
        </div>
      </div>

      <div class="p-6 space-y-3">
        <div class="rounded-xl border border-border overflow-hidden">
          <vxe-table
            ref="xTable1"
            height="700"
            :data="pagedData"
            :loading="store.loading"
            stripe
            border
            :cell-style="cellStyle"
            :column-config="{ resizable: true }"
            @cell-click="onRowClick"
          >
            <vxe-column field="name" title="Name" sortable min-width="240" show-overflow />
            <vxe-column field="AA" title="AA" sortable min-width="120" show-overflow />
            <vxe-column field="anticodon" title="Anticodon" sortable min-width="120" show-overflow />
            <vxe-column field="type" title="Type" sortable min-width="120" show-overflow />
            <vxe-column field="variants" title="Variants" min-width="280" :show-overflow="false" cell-class-name="trna-variants-cell">
              <template #default="{ row }">
                <div v-if="row.variants" class="flex flex-col gap-1 py-1">
                  <div
                    v-for="v in String(row.variants).split(';')"
                    :key="v"
                    class="text-xs rounded-md bg-muted px-2 py-1 text-foreground max-w-full break-words"
                  >
                    {{ v }}
                  </div>
                </div>
                <span v-else class="text-muted-foreground">-</span>
              </template>
            </vxe-column>
          </vxe-table>
        </div>

        <vxe-pager v-model:current-page="page1.curr" v-model:page-size="page1.size" :total="allFilteredData.length" />
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border flex items-center justify-between gap-4">
        <div>
          <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Modified tRNA (Modomics)</div>
          <div class="text-xs text-muted-foreground mt-1">GraphQL: modomics_species(species)</div>
        </div>
        <div class="flex items-center gap-2">
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="downloadAllModomics"
          >
            Download Whole
          </button>
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="downloadFilteredModomics"
          >
            Download Filtered
          </button>
        </div>
      </div>

      <div class="p-6">
        <div class="rounded-xl border border-border overflow-hidden">
          <vxe-table
            ref="xTable2"
            height="520"
            :data="store.modomicsRows"
            :loading="store.loading"
            stripe
            border
            show-overflow
            :column-config="{ resizable: true }"
          >
            <vxe-column field="name" title="Name" fixed="left" min-width="240">
              <template #default="{ row }">
                <span class="font-bold text-foreground" v-html="row.name_html || row.name"></span>
              </template>
            </vxe-column>
            <vxe-column
              v-for="col in modomicsColumns"
              :key="col.field"
              :field="col.field"
              :title="col.label"
              :min-width="col.width"
            >
              <template #default="{ row }">
                <template v-if="isModCell(row[col.field])">
                  <button
                    type="button"
                    class="inline-flex items-center rounded-md bg-primary px-2 py-0.5 text-xs font-bold text-white cursor-pointer hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/40"
                    title="Click to open modification view"
                    @click.stop="goToModification(row[col.field])"
                  >
                    <span v-html="row[col.field + '_html'] || row[col.field]"></span>
                  </button>
                </template>
                <template v-else>
                  <span v-html="row[col.field + '_html'] || row[col.field]"></span>
                </template>
              </template>
            </vxe-column>
          </vxe-table>
        </div>
      </div>
    </section>

    <section v-if="selectedSpecies === 'Homo sapiens'" class="space-y-6">
      <div class="bg-white rounded-2xl shadow-sm border border-border p-6">
        <TrnaExpression />
      </div>
      <div class="bg-white rounded-2xl shadow-sm border border-border p-6">
        <TrnaDe />
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { exportToCSV } from "@/utils/export";
import {
  AMINO_ACID_OPTIONS,
  ANTICODON_OPTIONS,
  TrnaEntryService,
  type TrnaSpecies,
} from "@/services/trnaEntryService";
import { useTrnaEntryStore } from "@/stores/trnaEntryStore";
import TrnaDe from "@/components/TrnaDe.vue";
import TrnaExpression from "@/components/TrnaExpression.vue";

const router = useRouter();
const store = useTrnaEntryStore();

const speciesList: TrnaSpecies[] = ["Homo sapiens", "Mus musculus", "Saccharomyces cerevisiae"];

const selectedSpecies = ref<TrnaSpecies>("Homo sapiens");
const selectedAminoAcid = ref("");
const selectedAnticodon = ref("");

const page1 = reactive({ curr: 1, size: 10 });

const allFilteredData = computed(() => {
  let data = store.trnaRows || [];
  if (selectedAminoAcid.value) data = data.filter((item) => item.AA === selectedAminoAcid.value);
  if (selectedAnticodon.value) data = data.filter((item) => item.anticodon === selectedAnticodon.value);
  return data;
});

const pagedData = computed(() => {
  const start = (page1.curr - 1) * page1.size;
  return allFilteredData.value.slice(start, start + page1.size);
});

watch([selectedSpecies, selectedAminoAcid, selectedAnticodon], () => {
  page1.curr = 1;
});

watch(selectedSpecies, async (sp) => {
  selectedAminoAcid.value = "";
  selectedAnticodon.value = "";
  await store.initPageData(sp);
});

const modomicsColumns = computed(() => TrnaEntryService.getModomicsColumns().slice(1));

const datasetBySpecies: Record<TrnaSpecies, string> = {
  "Homo sapiens": "hydro_HSA_HEK293T",
  "Mus musculus": "QuantM_MMU_Cortex",
  "Saccharomyces cerevisiae": "ARM_SCE",
};

const onRowClick = ({ row }: any) => {
  const spec = (row?.species as TrnaSpecies) || selectedSpecies.value;
  router.push({
    path: "/trna-view",
    query: { name: row.name, spec, dataset: datasetBySpecies[spec] },
  });
};

const cellStyle = ({ column }: any) => {
  if (column?.field === "variants") {
    return { whiteSpace: "normal", height: "auto" };
  }
  return {};
};

const reload = async () => store.initPageData(selectedSpecies.value);

const downloadAllTrna = () => exportToCSV(store.trnaRows as any[], "all_trna.csv");
const downloadFilteredTrna = () => exportToCSV(allFilteredData.value as any[], "filtered_trna.csv");
const downloadAllModomics = () => exportToCSV(store.modomicsRows as any[], "all_modomics.csv");

const xTable2 = ref<any>(null);
const downloadFilteredModomics = () => {
  const rows = xTable2.value?.getTableData?.()?.visibleData || store.modomicsRows;
  exportToCSV(rows as any[], "filtered_modomics.csv");
};

const isModCell = (value: unknown) => {
  const v = String(value ?? "").trim();
  if (!v) return false;
  if (v === "-") return false;
  if (v === "A" || v === "C" || v === "G" || v === "U") return false;
  return true;
};

const normalizeText = (value: unknown) => {
  const raw = String(value ?? "");
  const stripped = raw.replace(/<[^>]*>/g, "").replace(/&nbsp;/g, " ");
  return stripped.trim();
};

const goToModification = (value: unknown) => {
  const name = normalizeText(value);
  if (!name) return;
  router.push({ path: "/modification-view", query: { name } });
};

onMounted(async () => {
  await store.initPageData(selectedSpecies.value);
});
</script>

<style scoped>
:deep(.trna-variants-cell .vxe-cell) {
  white-space: normal !important;
  overflow: visible !important;
  height: auto !important;
}
</style>
