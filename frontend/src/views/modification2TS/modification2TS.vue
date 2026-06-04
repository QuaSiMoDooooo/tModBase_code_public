<template>
  <div class="p-6 bg-background min-h-screen space-y-6">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h1 class="text-2xl font-black tracking-tight text-foreground">Modification to tsRNA</h1>
          <p class="text-sm text-muted-foreground mt-1">Modification Position & tsRNA Cleavage Site</p>
        </div>
        <div class="flex items-center gap-2">
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="handleDownload(1, 'all')"
          >
            Download Whole
          </button>
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="handleDownload(1, 'filtered')"
          >
            Download Filtered
          </button>
        </div>
      </div>
    </header>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border">
        <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Table 1</div>
      </div>

      <div class="p-6" v-loading="store.loading1">
        <div class="rounded-xl border border-border overflow-hidden">
          <vxe-table
            ref="tableRef1"
            border
            stripe
            height="800"
            :data="pagedData"
            :row-config="{ isHover: true }"
          >
            <vxe-column field="name" width="140">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Name</div>
                  <input v-model="filterForm.name" class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm" />
                </div>
              </template>
            </vxe-column>

            <vxe-column field="mod" width="160">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Modification</div>
                  <input v-model="filterForm.mod" class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm" />
                </div>
              </template>
              <template #default="{ row }">
                <span v-html="row.modification_html"></span>
              </template>
            </vxe-column>

            <vxe-column field="position" width="100">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Position</div>
                  <input class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm opacity-0 pointer-events-none" tabindex="-1" />
                </div>
              </template>
            </vxe-column>

            <vxe-column field="tRF" width="200">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">tRF</div>
                  <input v-model="filterForm.tRF" class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm" />
                </div>
              </template>
            </vxe-column>

            <vxe-column field="type" width="120">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Type</div>
                  <input class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm opacity-0 pointer-events-none" tabindex="-1" />
                </div>
              </template>
              <template #default="{ row }">
                <span class="inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-bold" :class="getTypeClass(row.type)">
                  {{ row.type }}
                </span>
              </template>
            </vxe-column>

            <vxe-column field="tsRNAid" width="180">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">tsRNA ID</div>
                  <input class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm opacity-0 pointer-events-none" tabindex="-1" />
                </div>
              </template>
              <template #default="{ row }">
                <button type="button" class="text-primary font-bold hover:underline" @click.stop="toTS(row.tsRNAid)">
                  {{ row.tsRNAid }}
                </button>
              </template>
            </vxe-column>

            <vxe-column field="start" width="80">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Start</div>
                  <input class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm opacity-0 pointer-events-none" tabindex="-1" />
                </div>
              </template>
            </vxe-column>

            <vxe-column field="end" width="80">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">End</div>
                  <input class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm opacity-0 pointer-events-none" tabindex="-1" />
                </div>
              </template>
            </vxe-column>

            <vxe-column field="seq" min-width="260" show-overflow>
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Sequence</div>
                  <input class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm opacity-0 pointer-events-none" tabindex="-1" />
                </div>
              </template>
            </vxe-column>
          </vxe-table>
        </div>

        <div class="flex justify-center mt-4">
          <vxe-pager
            :current-page="tablePage.currentPage"
            :page-size="tablePage.pageSize"
            :total="afterFilterData.length"
            :layouts="['PrevPage', 'JumpNumber', 'NextPage', 'Total', 'Sizes']"
            @page-change="handlePageChange"
          />
        </div>
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border flex items-center justify-between gap-4">
        <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Table 2</div>
        <div class="flex items-center gap-2">
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="handleDownload(2, 'all')"
          >
            Download Whole
          </button>
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="handleDownload(2, 'filtered')"
          >
            Download Filtered
          </button>
        </div>
      </div>

      <div class="p-6" v-loading="store.loading2">
        <div class="rounded-xl border border-border overflow-hidden">
          <vxe-table ref="tableRef2" border auto-resize :data="store.rows2" :row-config="{ isHover: true }">
            <vxe-column field="tRNA" title="tRNA" width="160">
              <template #default="{ row }">
                <div class="space-y-1">
                  <div v-for="(item, i) in splitComma(row.tRNA)" :key="i" class="text-sm text-foreground">{{ item }}</div>
                </div>
              </template>
            </vxe-column>
            <vxe-column field="enz" title="Enzyme" width="150" />
            <vxe-column field="site" title="Site" width="120" />
            <vxe-column field="type" title="Type" width="120" />
            <vxe-column field="species" title="Species" width="160" />
            <vxe-column field="mechanism" title="Mechanism" min-width="240">
              <template #default="{ row }">
                <div class="whitespace-normal break-words leading-relaxed">{{ row.mechanism }}</div>
              </template>
            </vxe-column>
            <vxe-column field="ref" title="References" width="180">
              <template #default="{ row }">
                <div class="space-y-1">
                  <button
                    v-for="(id, idx) in splitSemi(row.ref)"
                    :key="idx"
                    type="button"
                    class="text-primary font-bold hover:underline"
                    @click="toPub(id)"
                  >
                    {{ id }}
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
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useModToTsrnaStore } from "@/stores/modToTsrnaStore";
import { ModToTsrnaService } from "@/services/modToTsrnaService";

const store = useModToTsrnaStore();
const tableRef1 = ref<any>(null);
const tableRef2 = ref<any>(null);

const tablePage = reactive({ currentPage: 1, pageSize: 20 });

const filterForm = reactive({
  name: "",
  mod: "",
  tRF: "",
});

const debounce = <T extends (...args: any[]) => void>(fn: T, waitMs: number) => {
  let t: number | undefined;
  return (...args: Parameters<T>) => {
    if (t) window.clearTimeout(t);
    t = window.setTimeout(() => fn(...args), waitMs);
  };
};

const resetToFirstPage = debounce(() => {
  tablePage.currentPage = 1;
}, 300);

watch(
  () => [filterForm.name, filterForm.mod, filterForm.tRF],
  () => resetToFirstPage()
);

const afterFilterData = computed(() => {
  const name = filterForm.name.trim().toLowerCase();
  const mod = filterForm.mod.trim().toLowerCase();
  const tRF = filterForm.tRF.trim().toLowerCase();
  const all = store.rows1 || [];
  return all.filter((item) => {
    return (
      (!name || String(item.name || "").toLowerCase().includes(name)) &&
      (!mod || String(item.mod || "").toLowerCase().includes(mod)) &&
      (!tRF || String(item.tRF || "").toLowerCase().includes(tRF))
    );
  });
});

const pagedData = computed(() => {
  const start = (tablePage.currentPage - 1) * tablePage.pageSize;
  return afterFilterData.value.slice(start, start + tablePage.pageSize);
});

const handlePageChange = ({ currentPage, pageSize }: any) => {
  tablePage.currentPage = currentPage;
  tablePage.pageSize = pageSize;
};

const getTypeClass = (type: string) => {
  const t = String(type || "");
  if (t === "tRF-i") return "bg-indigo-50 text-indigo-700 border-indigo-200";
  if (t === "tRF-5") return "bg-emerald-50 text-emerald-700 border-emerald-200";
  if (t === "tRF-3") return "bg-sky-50 text-sky-700 border-sky-200";
  if (t === "tRF-1") return "bg-amber-50 text-amber-700 border-amber-200";
  return "bg-muted/30 text-foreground border-border";
};

const splitSemi = (val: unknown) =>
  String(val || "")
    .split(";")
    .map((s) => s.trim())
    .filter(Boolean);

const splitComma = (val: unknown) =>
  String(val || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

const toTS = (id: string) => ModToTsrnaService.toTS(id);
const toPub = (id: string) => ModToTsrnaService.toPub(id);

const handleDownload = (idx: 1 | 2, mode: "all" | "filtered") => {
  const table = idx === 1 ? tableRef1.value : tableRef2.value;
  const allData = idx === 1 ? store.rows1 : store.rows2;
  const data = mode === "filtered" && table ? table.getAfterFullData() : allData;
  ModToTsrnaService.downloadCSV(data as any[], `mod_to_tsrna_${idx}_${mode}.csv`);
};

onMounted(async () => {
  await store.fetchAllData();
});
</script>
