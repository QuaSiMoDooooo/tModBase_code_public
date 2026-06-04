<template>
  <div class="p-6 bg-background min-h-screen space-y-6" v-loading="store.loading">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h1 class="text-2xl font-black tracking-tight text-foreground" v-html="titleHtml"></h1>
          <p class="text-sm text-muted-foreground mt-1">Modification view</p>
        </div>
      </div>
    </header>

    <section class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
        <div class="px-6 py-4 border-b border-border">
          <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Summary</div>
        </div>
        <div class="p-6">
          <MySummary :items="store.summaryItems" :loading="store.loading" />
        </div>
      </div>

      <div class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
        <div class="px-6 py-4 border-b border-border">
          <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Related Enzyme</div>
        </div>
        <div class="p-6">
          <div class="rounded-xl border border-border overflow-hidden">
            <vxe-table
              border
              stripe
              show-overflow
              height="420"
              :data="store.enzymeRows"
              :loading="store.loading"
              :row-config="{ isHover: true }"
              :column-config="{ resizable: true }"
              @cell-click="onEnzymeClick"
            >
              <vxe-column field="enz_name" title="Name" min-width="160" />
              <vxe-column field="category" title="Category" min-width="200">
                <template #default="{ row }">
                  <div v-for="item in splitAttr(row.category)" :key="item" class="text-sm text-foreground">{{ item }}</div>
                </template>
              </vxe-column>
              <vxe-column field="type" title="Type" min-width="160">
                <template #default="{ row }">
                  <div v-for="item in splitAttr(row.type)" :key="item" class="text-sm text-foreground">{{ item }}</div>
                </template>
              </vxe-column>
              <vxe-column field="position" title="Position" min-width="120" />
            </vxe-table>
          </div>
        </div>
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 py-4 border-b border-border">
        <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Known Modified tRNA</div>
      </div>
      <div class="p-6">
        <div class="rounded-xl border border-border overflow-hidden">
          <vxe-table
            border
            stripe
            show-overflow
            height="520"
            :data="store.modomicsRows"
            :loading="store.loading"
            :row-config="{ isHover: true }"
            :column-config="{ resizable: true }"
            @cell-click="onTrnaClick"
          >
            <vxe-column field="name" title="Name" fixed="left" min-width="240">
              <template #default="{ row }">
                <span class="font-bold text-foreground">{{ row.name }}</span>
              </template>
            </vxe-column>
            <vxe-column field="species" title="Species" min-width="180" show-overflow />
            <vxe-column
              v-for="col in modomicsColumns"
              :key="col.field"
              :field="col.field"
              :title="col.label"
              :min-width="col.width"
            >
              <template #default="{ row }">
                <div
                  class="inline-flex items-center rounded-md px-2 py-0.5"
                  :class="row[col.field] === modName ? 'bg-[#6688CC] text-white' : ''"
                >
                  <template v-if="shouldFormat(row[col.field])">
                    <span v-html="row[col.field + '_html'] || row[col.field]"></span>
                  </template>
                  <template v-else>
                    <span v-html="row[col.field + '_html'] || row[col.field]"></span>
                  </template>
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
import { computed, onMounted, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import MySummary from "@/components/MySummary.vue";
import { TrnaEntryService, type TrnaSpecies } from "@/services/trnaEntryService";
import { ModificationViewService } from "@/services/modificationViewService";
import { useModificationViewStore } from "@/stores/modificationViewStore";

const route = useRoute();
const router = useRouter();
const store = useModificationViewStore();

const modName = computed(() => String(route.query.name || "").trim());
const titleHtml = computed(() => ModificationViewService.formatModHtml(modName.value));

const splitAttr = (val: unknown) => ModificationViewService.splitSemi(String(val ?? ""));

const modomicsColumns = computed(() => TrnaEntryService.getModomicsColumns().slice(1));

const shouldFormat = (val: unknown) => {
  const s = String(val ?? "");
  if (!s) return false;
  return !s.startsWith("tRNA");
};

const onEnzymeClick = ({ row }: any) => {
  const name = String(row?.enz_name ?? "").trim();
  if (!name) return;
  const url = `#/enzyme-view?name=${encodeURIComponent(name)}`;
  window.open(window.location.origin + window.location.pathname + url, "_blank");
};

const datasetBySpecies: Record<TrnaSpecies, string> = {
  "Homo sapiens": "hydro_HSA_HEK293T",
  "Mus musculus": "QuantM_MMU_Cortex",
  "Saccharomyces cerevisiae": "ARM_SCE",
};

const onTrnaClick = ({ row }: any) => {
  const name = String(row?.name ?? "").trim();
  const spec = String(row?.species ?? "") as TrnaSpecies;
  if (!name || !spec || !(spec in datasetBySpecies)) return;
  router.push({ path: "/trna-view", query: { name, spec, dataset: datasetBySpecies[spec] } });
};

const load = async () => {
  if (!modName.value) return;
  await store.fetchAll(modName.value);
};

onMounted(load);
watch(() => route.query.name, load);
</script>

