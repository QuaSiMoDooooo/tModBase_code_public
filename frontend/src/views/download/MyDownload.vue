<template>
  <div class="p-6 bg-background min-h-screen space-y-6" v-loading="store.loading">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h1 class="text-2xl font-black tracking-tight text-foreground" style="color: #182978">Download</h1>
        </div>
      </div>
    </header>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="p-6 space-y-4">
        <div class="download-item">
          <div class="text-[17px] text-slate-600">Manually Colleted hg38 tRNA List:</div>
          <button type="button" class="download-btn" :disabled="store.downloading !== null" @click="store.downloadHg38()">
            Download
          </button>
        </div>
        <div class="download-item">
          <div class="text-[17px] text-slate-600">Manually Colleted mm39 tRNA List:</div>
          <button type="button" class="download-btn" :disabled="store.downloading !== null" @click="store.downloadMm39()">
            Download
          </button>
        </div>
        <div class="download-item">
          <div class="text-[17px] text-slate-600">Mismatch, Stop and Coverage in all Datasets:</div>
          <button type="button" class="download-btn" :disabled="store.downloading !== null" @click="store.downloadAllViews()">
            Download
          </button>
        </div>
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="p-6">
        <div class="text-[18px] text-slate-600 mb-4">Mismatch, Stop and Coverage Data in Selected Dataset:</div>
        <div class="rounded-xl border border-border overflow-hidden">
          <vxe-table
            border
            stripe
            :data="store.tableData"
            :loading="store.loadingTable"
            align="left"
            header-align="left"
            :row-config="{ isHover: true }"
            :column-config="{ resizable: true }"
          >
            <vxe-column field="species" title="Species" sortable />
            <vxe-column field="sample" title="Sample" sortable />
            <vxe-column field="technology" title="Technology" sortable />
            <vxe-column field="treatment" title="Treatment" sortable />
            <vxe-column field="dataset" title="Dataset" sortable min-width="200" show-overflow />
            <vxe-column title="Download" width="140" align="center">
              <template #default="{ row }">
                <button
                  type="button"
                  class="download-btn"
                  :disabled="store.downloading !== null || !row.dataset"
                  @click="store.downloadSelectedDataset(row.dataset)"
                >
                  Download
                </button>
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
import { useDownloadStore } from "@/stores/downloadStore";

const store = useDownloadStore();

onMounted(() => {
  store.loadTableData();
});
</script>

<style scoped>
.download-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.download-btn {
  height: 36px;
  padding: 0 14px;
  border-radius: 8px;
  border: 1px solid #dcdfe6;
  background: #ffffff;
  color: #333333;
  font-size: 16px;
  transition: all 0.2s;
}
.download-btn:hover {
  background-color: #f5f7fa;
  border-color: #182978;
  color: #182978;
}
.download-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
</style>
