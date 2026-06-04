<template>
  <div class="p-6 bg-background min-h-screen space-y-6" v-loading="store.loading">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h1 class="text-2xl font-black tracking-tight text-foreground">{{ enzymeName }}</h1>
          <p class="text-sm text-muted-foreground mt-1">Enzyme view</p>
        </div>
      </div>
    </header>

    <section class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div class="bg-white rounded-2xl shadow-sm border border-border p-6">
        <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700 mb-4">Summary</div>
        <MySummary :items="store.summaryItems" :loading="store.loading" />
      </div>

      <div class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
        <div class="px-6 py-4 border-b border-border">
          <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700">Related Modification</div>
        </div>
        <div class="p-6">
          <div class="rounded-xl border border-border overflow-hidden">
            <vxe-table border show-overflow :data="store.relatedMods" :loading="store.loading" @cell-click="onCellClickModification">
              <vxe-column field="mod_name" title="Name" width="140">
                <template #default="{ row }">
                  <span class="text-primary font-bold cursor-pointer hover:underline" v-html="row.mod_name_html"></span>
                </template>
              </vxe-column>
              <vxe-column field="mod_category" title="Category" min-width="200">
                <template #default="{ row }">
                  <div v-for="(item, idx) in splitSemi(row.mod_category)" :key="idx" class="text-sm text-foreground">
                    {{ item }}
                  </div>
                </template>
              </vxe-column>
              <vxe-column field="substrate" title="Substrate" min-width="160">
                <template #default="{ row }">
                  <div v-for="(item, idx) in splitSemi(row.substrate)" :key="idx" class="text-sm text-foreground">
                    {{ item }}
                  </div>
                </template>
              </vxe-column>
              <vxe-column field="position" title="Position" min-width="140">
                <template #default="{ row }">
                  <div v-for="(item, idx) in splitSemi(row.position)" :key="idx" class="text-sm text-foreground">
                    {{ item }}
                  </div>
                </template>
              </vxe-column>
            </vxe-table>
          </div>
        </div>
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <div class="text-sm font-black tracking-[0.2em] uppercase text-slate-700 mb-4">Expression in Cancers</div>
      <EnzExpression :name="enzymeName" />
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import MySummary from "@/components/MySummary.vue";
import EnzExpression from "@/components/EnzExpression.vue";
import { useEnzymeViewStore } from "@/stores/enzymeViewStore";

const route = useRoute();
const router = useRouter();
const store = useEnzymeViewStore();

const enzymeName = computed(() => String(route.query.name || "").trim());

const splitSemi = (val: unknown) =>
  String(val || "")
    .split(";")
    .map((s) => s.trim())
    .filter(Boolean);

const initPageData = async () => {
  const name = enzymeName.value;
  if (!name) return;
  await store.fetchAll(name);
};

const onCellClickModification = ({ row }: any) => {
  const name = String(row?.mod_name ?? "").trim();
  if (!name) return;
  router.push({ path: "/modification-view", query: { name } });
};

onMounted(async () => {
  await initPageData();
});

watch(
  () => route.query.name,
  async () => {
    await initPageData();
  }
);
</script>

