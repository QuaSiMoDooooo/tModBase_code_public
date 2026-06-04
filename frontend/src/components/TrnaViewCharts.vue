<template>
  <div class="w-full">
    <div class="grid grid-cols-1 xl:grid-cols-[420px_1fr] gap-6">
      <div class="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">
        <div class="px-4 py-3 border-b border-slate-100 flex items-center justify-between">
          <div class="text-sm font-semibold text-slate-900">Datasets</div>
          <div class="text-xs text-slate-500" v-if="loading">Loading…</div>
        </div>

        <div class="p-4 space-y-3">
          <div class="flex flex-wrap gap-2" v-if="selectedDatasets.length">
            <button
              v-for="ds in selectedDatasets"
              :key="ds"
              type="button"
              class="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              @click="removeDataset(ds)"
              :title="`Remove ${ds}`"
            >
              <span class="truncate max-w-[240px]">{{ ds }}</span>
              <span class="text-slate-400">×</span>
            </button>
          </div>

          <div class="flex items-center gap-2">
            <input
              v-model="filterText"
              class="h-9 w-full rounded-md border border-slate-200 bg-white px-3 text-sm text-slate-900 outline-none focus:ring-2 focus:ring-indigo-500/30"
              placeholder="Search dataset…"
            />
            <button
              type="button"
              class="h-9 shrink-0 rounded-md bg-indigo-600 px-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50 disabled:hover:bg-indigo-600"
              :disabled="checkedDatasets.size === 0"
              @click="applyChecked"
            >
              Add
            </button>
          </div>

          <div v-if="error" class="text-sm text-red-600 break-all">{{ error }}</div>

          <div class="max-h-[420px] overflow-auto rounded-md border border-slate-200">
            <div
              v-for="row in filteredRows"
              :key="row.dataset"
              class="flex items-start gap-3 px-3 py-2 border-b border-slate-100 last:border-b-0 hover:bg-slate-50"
            >
              <input
                class="mt-0.5 h-4 w-4"
                type="checkbox"
                :checked="checkedDatasets.has(row.dataset)"
                @change="toggleChecked(row.dataset)"
              />
              <div class="min-w-0">
                <div class="text-sm font-medium text-slate-900 truncate">{{ row.dataset }}</div>
                <div class="text-xs text-slate-500 truncate">
                  <span v-if="row.species">{{ row.species }}</span>
                  <span v-if="row.sample"> · {{ row.sample }}</span>
                  <span v-if="row.technology"> · {{ row.technology }}</span>
                </div>
              </div>
              <div class="ml-auto text-[10px] text-slate-400" v-if="row.under_construction">WIP</div>
            </div>
          </div>
        </div>
      </div>

      <div class="space-y-4">
        <div v-if="!selectedDatasets.length" class="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-10 text-center text-slate-500">
          Select datasets to render charts.
        </div>

        <TrnaViewChartItem
          v-for="ds in selectedDatasets"
          :key="ds"
          :trna-name="trnaName"
          :dataset-name="ds"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { gqlRequest } from '@/services/config'
import TrnaViewChartItem from '@/components/TrnaViewChartItem.vue'

type DatasetEntry = {
  dataset: string
  species: string
  sample: string
  technology: string
  treatment: string
  gse: string
  gsm: string
  srr: string
  under_construction: number
}

type AllDatasetEntriesResult =
  | { __typename: 'DatasetEntryList'; total_count: number; items: DatasetEntry[]; trace_id?: string }
  | { __typename: 'ErrorMessage'; message: string; code?: string }

const props = defineProps<{
  trnaName: string
  defaultDataset?: string
}>()

const loading = ref(false)
const error = ref<string | null>(null)
const rows = ref<DatasetEntry[]>([])
const filterText = ref('')
const checkedDatasets = ref<Set<string>>(new Set())
const selectedDatasets = ref<string[]>([])

const filteredRows = computed(() => {
  const q = filterText.value.trim().toLowerCase()
  const list = rows.value
  if (!q) return list
  return list.filter((r) => String(r.dataset || '').toLowerCase().includes(q))
})

const toggleChecked = (dataset: string) => {
  const next = new Set(checkedDatasets.value)
  if (next.has(dataset)) next.delete(dataset)
  else next.add(dataset)
  checkedDatasets.value = next
}

const applyChecked = () => {
  const existing = new Set(selectedDatasets.value)
  const merged = [...selectedDatasets.value]
  for (const ds of checkedDatasets.value) {
    if (!existing.has(ds)) merged.push(ds)
  }
  selectedDatasets.value = merged
  checkedDatasets.value = new Set()
}

const removeDataset = (dataset: string) => {
  selectedDatasets.value = selectedDatasets.value.filter((d) => d !== dataset)
}

const initDefault = () => {
  const ds = String(props.defaultDataset || '').trim()
  if (!ds) return
  if (selectedDatasets.value.includes(ds)) return
  selectedDatasets.value = [ds, ...selectedDatasets.value]
}

const fetchAllDatasetEntries = async () => {
  const query = `
    query {
      all_dataset_entries {
        __typename
        ... on DatasetEntryList {
          total_count
          items { dataset species sample technology treatment gse gsm srr under_construction }
        }
        ... on ErrorMessage { message code }
      }
    }
  `

  loading.value = true
  error.value = null
  try {
    const res = await gqlRequest({ query })
    const result = (res as any)?.data?.all_dataset_entries as AllDatasetEntriesResult | undefined
    if (!result) throw new Error('Empty response')
    if (result.__typename === 'ErrorMessage') throw new Error(result.message || 'Query error')
    rows.value = Array.isArray(result.items) ? result.items : []
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
    rows.value = []
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  initDefault()
  await fetchAllDatasetEntries()
})
</script>
