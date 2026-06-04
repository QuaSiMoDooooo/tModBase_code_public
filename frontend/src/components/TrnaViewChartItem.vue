<template>
  <div class="w-full rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">
    <div class="flex items-center justify-between px-4 py-3 border-b border-slate-100">
      <div class="flex items-center gap-2">
        <div class="h-2.5 w-2.5 rounded-full bg-emerald-500" />
        <div class="text-sm font-semibold text-slate-900">{{ datasetName }}</div>
      </div>
      <div class="text-xs text-slate-500" v-if="loading">Loading…</div>
    </div>

    <div class="px-4 py-3">
      <div v-if="error" class="text-sm text-red-600 break-all">{{ error }}</div>
      <div ref="chartEl" class="w-full h-[480px]" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import { gqlRequest } from '@/services/config'

type TrnaViewChartEntity = {
  id: number
  name: string
  dataset: string
  modified_sequence?: string
  cov?: number[]
  stop?: number[]
  per_mismatch?: number[][]
  cov_ng?: number[]
  stop_ng?: number[]
  per_mismatch_ng?: number[][]
}

type TrnaViewChartResult =
  | { __typename: 'TrnaViewChartList'; total_count: number; items: TrnaViewChartEntity[]; trace_id?: string }
  | { __typename: 'ErrorMessage'; message: string; code?: string }

const props = defineProps<{
  trnaName: string
  datasetName: string
}>()

const chartEl = ref<HTMLElement | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)

let chart: echarts.ECharts | null = null

const buildOption = (raw: TrnaViewChartEntity) => {
  const cov =
    Array.isArray(raw?.cov_ng) && raw.cov_ng.length > 0 ? raw.cov_ng : Array.isArray(raw?.cov) ? raw.cov : []
  const stop =
    Array.isArray(raw?.stop_ng) && raw.stop_ng.length > 0 ? raw.stop_ng : Array.isArray(raw?.stop) ? raw.stop : []
  const perMismatch =
    Array.isArray(raw?.per_mismatch_ng) && raw.per_mismatch_ng.length > 0
      ? raw.per_mismatch_ng
      : Array.isArray(raw?.per_mismatch)
        ? raw.per_mismatch
        : []

  const xData = cov.map((_, i) => i + 1)

  const baseTracks = [0, 1, 2, 3].map((baseIdx) =>
    perMismatch.map((row) => (Array.isArray(row) ? (row[baseIdx] ?? 0) : 0))
  )

  return {
    tooltip: { trigger: 'axis' },
    legend: { top: 8 },
    grid: { left: 40, right: 40, top: 52, bottom: 36, containLabel: true },
    xAxis: { type: 'category', data: xData },
    yAxis: [
      { type: 'value', name: 'coverage' },
      { type: 'value', name: 'stop/mismatch', min: 0, max: 1 },
    ],
    series: [
      {
        name: 'coverage',
        type: 'line',
        symbol: 'none',
        data: cov,
        itemStyle: { color: '#C0C4CC' },
        areaStyle: { color: '#C0C4CC', opacity: 0.28 },
        z: 0,
      },
      {
        name: 'stop rate',
        type: 'line',
        symbol: 'none',
        smooth: true,
        yAxisIndex: 1,
        data: stop,
        itemStyle: { color: '#182978' },
        z: 10,
      },
      ...(['A', 'C', 'G', 'T'] as const).map((label, i) => ({
        name: `${label} mismatch %`,
        type: 'bar',
        stack: 'base',
        yAxisIndex: 1,
        data: baseTracks[i],
        itemStyle: { color: ['#5DAA68', '#6688CC', '#F4DB7D', '#FF6A3D'][i] },
        z: 9,
      })),
    ],
  }
}

const fetchChart = async (): Promise<TrnaViewChartEntity | null> => {
  const query = `
    query GetChart($name: String!, $dataset: String!) {
      trna_view_chart(name: $name, dataset: $dataset) {
        __typename
        ... on TrnaViewChartList {
          total_count
          items { id name dataset modified_sequence cov stop per_mismatch cov_ng stop_ng per_mismatch_ng }
        }
        ... on ErrorMessage { message code }
      }
    }
  `

  const res = await gqlRequest({
    query,
    variables: { name: props.trnaName, dataset: props.datasetName },
  })

  const result = (res as any)?.data?.trna_view_chart as TrnaViewChartResult | undefined
  if (!result) throw new Error('Empty response')
  if (result.__typename === 'ErrorMessage') throw new Error(result.message || 'Query error')

  const item = Array.isArray(result.items) ? result.items[0] : null
  return item || null
}

const render = async () => {
  if (!chart || !chartEl.value) return
  if (!props.trnaName || !props.datasetName) return

  loading.value = true
  error.value = null
  try {
    const raw = await fetchChart()
    if (!raw) {
      chart.clear()
      error.value = 'No chart data'
      return
    }
    chart.setOption(buildOption(raw), true)
  } catch (e) {
    chart.clear()
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    loading.value = false
  }
}

const handleResize = () => {
  chart?.resize()
}

onMounted(async () => {
  if (chartEl.value) chart = echarts.init(chartEl.value)
  window.addEventListener('resize', handleResize)
  await render()
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  chart?.dispose()
  chart = null
})

watch(
  () => [props.trnaName, props.datasetName],
  async () => {
    await render()
  }
)
</script>
