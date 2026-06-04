<template>
  <div class="p-6 bg-background min-h-screen space-y-6" v-loading="store.loading">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h1 class="text-2xl font-black tracking-tight text-foreground">Enzymes</h1>
          <p class="text-sm text-muted-foreground mt-1">Enzyme dictionary</p>
        </div>
        <div class="flex items-center gap-2">
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="download(store.rows)"
          >
            Download Whole
          </button>
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="download(filteredRows)"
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
      <div class="p-6 space-y-5">
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div class="space-y-2">
            <div class="text-sm font-bold text-slate-700">Category</div>
            <div class="flex flex-wrap gap-2">
              <button
                v-for="c in CATEGORY_OPTIONS"
                :key="c"
                type="button"
                class="h-9 px-3 rounded-md border text-sm font-bold"
                :class="store.filters.categoryChecked.includes(c) ? 'bg-primary text-white border-primary' : 'bg-white text-foreground border-border hover:bg-muted/30'"
                @click="toggleCategory(c)"
              >
                {{ c }}
              </button>
            </div>
          </div>

          <div class="space-y-2">
            <div class="text-sm font-bold text-slate-700">Type</div>
            <div class="flex flex-wrap gap-2">
              <button
                v-for="t in TYPE_OPTIONS"
                :key="t"
                type="button"
                class="h-9 px-3 rounded-md border text-sm font-bold"
                :class="store.filters.typeChecked.includes(t) ? 'bg-primary text-white border-primary' : 'bg-white text-foreground border-border hover:bg-muted/30'"
                @click="toggleType(t)"
              >
                {{ t }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border">
        <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Enzyme Table</div>
      </div>

      <div class="p-6 space-y-3">
        <div class="rounded-xl border border-border overflow-hidden">
          <vxe-table border stripe show-overflow height="680" :data="pagedRows" :loading="store.loading" @cell-click="onRowClick">
            <vxe-column field="name" title="Name" width="180">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Name</div>
                  <input
                    v-model="store.filters.columnKeywords.name"
                    class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
                    placeholder="Search..."
                  />
                </div>
              </template>
            </vxe-column>

            <vxe-column field="full_name" title="Full Name" min-width="420">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Full Name</div>
                  <input
                    v-model="store.filters.columnKeywords.full_name"
                    class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
                    placeholder="Search..."
                  />
                </div>
              </template>
            </vxe-column>

            <vxe-column field="category" title="Category" width="220">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Category</div>
                  <input
                    v-model="store.filters.columnKeywords.category"
                    class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
                    placeholder="Search..."
                  />
                </div>
              </template>
              <template #default="{ row }">
                <div v-for="(item, idx) in splitSemi(row.category)" :key="idx" class="text-sm text-foreground">{{ item }}</div>
              </template>
            </vxe-column>

            <vxe-column field="type" title="Type" width="180">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Type</div>
                  <input
                    v-model="store.filters.columnKeywords.type"
                    class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
                    placeholder="Search..."
                  />
                </div>
              </template>
              <template #default="{ row }">
                <div v-for="(item, idx) in splitSemi(row.type)" :key="idx" class="text-sm text-foreground">{{ item }}</div>
              </template>
            </vxe-column>
          </vxe-table>
        </div>

        <vxe-pager v-model:current-page="store.pagination.currentPage" v-model:page-size="store.pagination.pageSize" :total="filteredRows.length" />
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <EnzymeDe />
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, watch } from "vue";
import { EnzymeEntryService } from "@/services/enzymeEntryService";
import { useEnzymeEntryStore } from "@/stores/enzymeEntryStore";
import EnzymeDe from "@/components/EnzymeDe.vue";

const store = useEnzymeEntryStore();

const CATEGORY_OPTIONS = ["Methylation", "Deaminase", "Pseudouridylase"] as const;
const TYPE_OPTIONS = ["writer", "eraser"] as const;

const splitSemi = (val: unknown) =>
  String(val || "")
    .split(";")
    .map((s) => s.trim())
    .filter(Boolean);

const filteredRows = computed(() => store.filteredRows);

const pagedRows = computed(() => {
  const start = (store.pagination.currentPage - 1) * store.pagination.pageSize;
  return filteredRows.value.slice(start, start + store.pagination.pageSize);
});

watch(
  () => [store.filters.categoryChecked.slice().join("|"), store.filters.typeChecked.slice().join("|"), JSON.stringify(store.filters.columnKeywords)],
  () => {
    store.resetPage();
  }
);

const toggleInArray = (arr: string[], value: string) => {
  const idx = arr.indexOf(value);
  if (idx >= 0) arr.splice(idx, 1);
  else arr.push(value);
};

const toggleCategory = (c: string) => {
  toggleInArray(store.filters.categoryChecked, c);
};

const toggleType = (t: string) => {
  toggleInArray(store.filters.typeChecked, t);
};

const onRowClick = ({ row }: any) => {
  const name = String(row?.name ?? "").trim();
  if (!name) return;
  const url = `#/enzyme-view?name=${encodeURIComponent(name)}`;
  window.open(window.location.origin + window.location.pathname + url, "_blank");
};

const download = (rows: any[]) => {
  EnzymeEntryService.downloadCSV(rows, "tmodbase_enzyme.csv");
};

onMounted(async () => {
  await store.fetchList();
});
</script>

