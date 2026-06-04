<template>
  <div class="p-6 bg-background min-h-screen space-y-6" v-loading="store.loading">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h1 class="text-2xl font-black tracking-tight text-foreground" style="color: #182978">Modification to Variations</h1>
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
            round
            stripe
            height="800"
            :data="pageData"
            :column-config="{ resizable: true }"
            :row-config="{ isHover: true }"
          >
            <vxe-column field="parent" title="tRNA" sortable />
            <vxe-column field="child" title="tRNA Variants" sortable />

            <vxe-column field="modification" title="Modification">
              <template #default="{ row }">
                <span v-html="row.modification_html || ''"></span>
              </template>
            </vxe-column>

            <vxe-column field="chromosome" title="Chromosome" />
            <vxe-column field="position" title="Position" />

            <vxe-column field="snp" title="dbSNP ID">
              <template #default="{ row }">
                <button type="button" class="snp-link" @click.stop="toSNP(row.snp)">
                  <span>{{ row.snp }}</span>
                  <ExternalLink class="icon-jump" />
                </button>
              </template>
            </vxe-column>

            <vxe-column field="type" title="Variation Type" align="center">
              <template #default="{ row }">
                <span :class="['type-tag', `tag-${normalizeType(row.type)}`]">
                  {{ normalizeType(row.type) }}
                </span>
              </template>
            </vxe-column>

            <vxe-column field="alleles" title="Alleles" />
          </vxe-table>
        </div>

        <div class="flex justify-center mt-4">
          <vxe-pager
            :layouts="['PrevJump', 'PrevPage', 'Number', 'NextPage', 'NextJump', 'Sizes', 'FullJump', 'Total']"
            :current-page="tablePage.currentPage"
            :page-size="tablePage.pageSize"
            :total="totalData"
            @page-change="handlePageChange"
          />
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from "vue";
import { ExternalLink } from "lucide-vue-next";
import { useModToVarStore } from "@/stores/modToVarStore";
import { ModToVarService } from "@/services/modToVarService";

type ExternalForm = { selected_species?: string };

const props = defineProps<{ form?: ExternalForm; start_end?: unknown }>();

const store = useModToVarStore();
const xTable = ref<any>(null);

const tablePage = reactive({
  currentPage: 1,
  pageSize: 20,
});

const pageData = computed(() => {
  const start = (tablePage.currentPage - 1) * tablePage.pageSize;
  const end = tablePage.currentPage * tablePage.pageSize;
  return store.rows.slice(start, end);
});

const totalData = computed(() => store.rows.length);

const handlePageChange = ({ currentPage, pageSize }: { currentPage: number; pageSize: number }) => {
  tablePage.currentPage = currentPage;
  tablePage.pageSize = pageSize;
};

const toSNP = (rs: string) => ModToVarService.toSNP(rs);

const handleExport = (onlyFiltered: boolean) => {
  const data = onlyFiltered ? xTable.value?.getAfterFullData?.() || pageData.value : store.rows;
  ModToVarService.downloadCSV(data, "tmodbase_variation.csv");
};

const normalizeType = (val: unknown) => String(val || "").trim().toLowerCase();

onMounted(() => {
  store.fetchSnpData();
});

watch(
  () => props.form?.selected_species,
  (val) => {
    if (!val) return;
    const column = xTable.value?.getColumnByField?.("parent");
    if (!column) return;
    xTable.value.setFilter(column, [{ value: val, checked: true }]);
    xTable.value.updateData?.();
  },
  { deep: true }
);
</script>

<style scoped>
.snp-link {
  color: #409eff;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.snp-link:hover {
  text-decoration: underline;
}
.icon-jump {
  width: 14px;
  height: 14px;
}
.type-tag {
  color: #ffffff;
  padding: 2px 10px;
  border-radius: 4px;
  font-size: 12px;
  display: inline-block;
  min-width: 70px;
  text-align: center;
}
.tag-snv {
  background-color: #5daa68;
}
.tag-deletion {
  background-color: #6688cc;
}
.tag-indel {
  background-color: #f4db7d;
  color: #1f2937;
}
.tag-insertion {
  background-color: #ff6a3d;
}
:deep(.vxe-table--render-default .vxe-body--column) {
  line-height: 24px;
}
</style>
