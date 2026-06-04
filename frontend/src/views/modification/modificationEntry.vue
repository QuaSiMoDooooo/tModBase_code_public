<template>
  <div class="p-6 bg-background min-h-screen space-y-6" v-loading="store.loading">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h1 class="text-2xl font-black tracking-tight text-foreground">Modifications</h1>
          <p class="text-sm text-muted-foreground mt-1">Modification dictionary</p>
        </div>
        <div class="flex items-center gap-2">
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="store.downloadCSV(store.rows, 'tmodbase_modification.csv')"
          >
            Download Whole
          </button>
          <button
            type="button"
            class="h-9 px-3 rounded-md bg-primary text-white text-sm font-bold hover:opacity-95"
            @click="store.downloadCSV(store.filteredRows, 'filtered_modification.csv')"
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
        <div class="space-y-2">
          <div class="text-sm font-bold text-slate-700">Reference</div>
          <div class="flex flex-wrap gap-2">
            <button
              v-for="ref in store.options.reference"
              :key="ref"
              type="button"
              class="h-9 px-4 rounded-md border text-sm font-bold transition-colors"
              :style="refButtonStyle(ref, store.quickFilters.reference.includes(ref))"
              @click="toggleReference(ref)"
            >
              {{ ref }}
            </button>
          </div>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div class="space-y-2">
            <div class="text-sm font-bold text-slate-700">Category</div>
            <div class="flex flex-wrap gap-2">
              <button
                v-for="c in store.options.category"
                :key="c"
                type="button"
                class="h-9 px-3 rounded-md border text-sm font-bold"
                :class="store.quickFilters.category.includes(c) ? 'bg-primary text-white border-primary' : 'bg-white text-foreground border-border hover:bg-muted/30'"
                @click="toggleCategory(c)"
              >
                {{ c }}
              </button>
            </div>
          </div>

          <div class="space-y-2">
            <div class="text-sm font-bold text-slate-700">Site</div>
            <div class="flex flex-wrap gap-2">
              <button
                v-for="s in store.options.site"
                :key="s"
                type="button"
                class="h-9 px-3 rounded-md border text-sm font-bold"
                :class="store.quickFilters.site.includes(s) ? 'bg-primary text-white border-primary' : 'bg-white text-foreground border-border hover:bg-muted/30'"
                @click="toggleSite(s)"
              >
                {{ s }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border">
        <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Modification Table</div>
      </div>

      <div class="p-6">
        <div class="rounded-xl border border-border overflow-hidden">
          <vxe-table
            border
            stripe
            show-overflow
            :data="store.filteredRows"
            :loading="store.loading"
            :row-config="{ isHover: true }"
            @cell-click="onCellClick"
          >
            <vxe-column field="name" width="180">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Name</div>
                  <input
                    v-model="store.search.name"
                    class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
                    placeholder="use Y for Ψ"
                  />
                </div>
              </template>
              <template #default="{ row }">
                <span class="text-foreground" v-html="row.name_html || row.name"></span>
              </template>
            </vxe-column>

            <vxe-column field="full_name" min-width="260">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Full Name</div>
                  <input
                    v-model="store.search.full_name"
                    class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
                    placeholder="Search..."
                  />
                </div>
              </template>
            </vxe-column>

            <vxe-column field="reference" width="140" align="center">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Reference</div>
                  <input
                    v-model="store.search.reference"
                    class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
                    placeholder="G,C,A,U"
                  />
                </div>
              </template>
              <template #default="{ row }">
                <span class="inline-flex items-center rounded-md px-2 py-0.5 text-xs font-bold text-white" :style="refTagStyle(row.reference)">
                  {{ row.reference || "-" }}
                </span>
              </template>
            </vxe-column>

            <vxe-column field="category" min-width="220">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Category</div>
                  <input
                    v-model="store.search.category"
                    class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
                    placeholder="Search..."
                  />
                </div>
              </template>
              <template #default="{ row }">
                <div v-for="item in row.categoryList" :key="item" class="text-sm text-foreground">{{ item }}</div>
              </template>
            </vxe-column>

            <vxe-column field="site" min-width="220">
              <template #header>
                <div class="flex flex-col gap-2 py-2">
                  <div class="text-sm font-bold text-foreground">Site</div>
                  <input
                    v-model="store.search.site"
                    class="h-8 w-full rounded-md border border-border bg-white px-2 text-sm text-foreground outline-none focus:ring-2 focus:ring-ring/30"
                    placeholder="Search..."
                  />
                </div>
              </template>
              <template #default="{ row }">
                <div v-for="item in row.siteList" :key="item" class="text-sm text-foreground">{{ item }}</div>
              </template>
            </vxe-column>
          </vxe-table>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from "vue";
import { useRouter } from "vue-router";
import { useModificationEntryStore } from "@/stores/modificationEntryStore";

const router = useRouter();
const store = useModificationEntryStore();

const onCellClick = ({ row }: any) => {
  if (!row?.name) return;
  router.push({ path: "/modification-view", query: { dataset: "none", name: row.name } });
};

const toggleInArray = (arr: string[], value: string) => {
  const idx = arr.indexOf(value);
  if (idx >= 0) arr.splice(idx, 1);
  else arr.push(value);
};

const toggleReference = (ref: string) => {
  toggleInArray(store.quickFilters.reference, ref);
  store.syncRef();
};

const toggleCategory = (c: string) => {
  toggleInArray(store.quickFilters.category, c);
  store.syncCategory();
};

const toggleSite = (s: string) => {
  toggleInArray(store.quickFilters.site, s);
  store.syncSite();
};

const refColorMap: Record<string, string> = {
  A: "#5DAA68",
  C: "#6688CC",
  G: "#F4DB7D",
  U: "#FF6A3D",
};

const refTagStyle = (ref: string) => {
  const bg = refColorMap[String(ref || "").trim()] || "#94a3b8";
  const fg = String(ref || "").trim() === "G" ? "#111827" : "#ffffff";
  return { backgroundColor: bg, color: fg };
};

const refButtonStyle = (ref: string, active: boolean) => {
  const bg = refColorMap[String(ref || "").trim()] || "transparent";
  if (active) return { backgroundColor: bg, borderColor: bg, color: ref === "G" ? "#111827" : "#ffffff" };
  return { backgroundColor: "#ffffff", borderColor: "hsl(var(--border))", color: "hsl(var(--foreground))" };
};

onMounted(async () => {
  await store.loadList();
});
</script>

<style scoped>
:deep(.vxe-body--row) {
  cursor: pointer;
}
</style>

