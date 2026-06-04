<script setup lang="ts">
import { ref, computed } from 'vue'
import { ChevronDown, X, Check, Search } from 'lucide-vue-next'
import Popover from '@/components/ui/popover/Popover.vue'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

interface Props {
  modelValue: string[]
  options: any[]
  label: string
  placeholder?: string
}

const props = defineProps<Props>()
const emit = defineEmits(['update:selectedSample', 'update:selectedTech', 'update:modelValue'])

const searchQuery = ref('')

// 1. 拍平数据方便快速搜索和多选
const flattenedOptions = computed(() => {
  const res: any[] = []
  const walk = (list: any[]) => {
    list.forEach(i => {
      res.push(i)
      if (i.children) walk(i.children)
    })
  }
  if (props.options) walk(props.options)
  
  // 过滤搜索结果
  if (!searchQuery.value) return res
  return res.filter(opt => 
    opt.label.toLowerCase().includes(searchQuery.value.toLowerCase())
  )
})

const toggle = (val: string) => {
  const next = props.modelValue.includes(val)
    ? props.modelValue.filter(v => v !== val)
    : [...props.modelValue, val]
  emit('update:modelValue', next)
}
</script>

<template>
  <div class="flex flex-col gap-2 min-w-[280px]">
    <!-- 标签标题 -->
    <span class="text-[11px] font-black text-primary/70 uppercase tracking-widest ml-1 italic">
      {{ label }}
    </span>

    <Popover class="w-[320px]">
      <template #default>
        <!-- 触发按钮：模拟 Cascader 输入框 -->
        <div class="flex min-h-10 w-full items-center justify-between rounded-xl border border-input bg-background px-3 py-2 text-sm cursor-pointer hover:bg-accent/50 transition-all shadow-sm">
          <div class="flex flex-wrap gap-1">
            <span v-if="!modelValue.length" class="text-muted-foreground/50 italic">
              {{ placeholder || 'Select items...' }}
            </span>
            <Badge 
              v-for="v in modelValue" 
              :key="v" 
              class="bg-primary/10 text-primary border-primary/20 hover:bg-primary/20 transition-colors"
            >
              {{ v }}
              <X class="ml-1 w-3 h-3 cursor-pointer" @click.stop="toggle(v)" />
            </Badge>
          </div>
          <ChevronDown class="w-4 h-4 opacity-40 ml-2" />
        </div>
      </template>

      <template #content>
        <div class="flex flex-col gap-2">
          <!-- 搜索框 -->
          <div class="relative flex items-center border-b pb-2 mb-1">
            <Search class="absolute left-2 w-4 h-4 text-muted-foreground opacity-50" />
            <input 
              v-model="searchQuery"
              placeholder="Search..."
              class="w-full pl-8 pr-2 py-1 text-sm bg-transparent outline-none placeholder:text-muted-foreground/50"
              @click.stop
            />
          </div>

          <!-- 选项列表 (滚动区) -->
          <div class="flex flex-col gap-0.5 max-h-[260px] overflow-y-auto scrollbar-thin">
            <div 
              v-for="opt in flattenedOptions" 
              :key="opt.value"
              @click="toggle(opt.value)"
              class="flex items-center justify-between p-2 rounded-lg hover:bg-accent/80 cursor-pointer text-[13px] transition-colors group"
            >
              <span :class="modelValue.includes(opt.value) ? 'text-primary font-bold' : 'text-foreground/80'">
                {{ opt.label }}
              </span>
              <Check 
                v-if="modelValue.includes(opt.value)" 
                class="w-4 h-4 text-primary animate-in zoom-in-50 duration-200" 
              />
            </div>
            <div v-if="flattenedOptions.length === 0" class="py-6 text-center text-xs text-muted-foreground italic">
              No results found.
            </div>
          </div>
        </div>
      </template>
    </Popover>
  </div>
</template>

<style scoped>
/* 隐藏滚动条但保留滚动功能 (可选) */
.scrollbar-thin::-webkit-scrollbar {
  width: 4px;
}
.scrollbar-thin::-webkit-scrollbar-thumb {
  background: hsl(var(--border));
  border-radius: 10px;
}
</style>
