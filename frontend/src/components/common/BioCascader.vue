<!-- src/components/common/BioCascader.vue -->
<script setup lang="ts">
import { ChevronDown } from 'lucide-vue-next'

const props = defineProps<{
  modelValue: any[]
  options: any[]
  label: string
  placeholder?: string
}>()

// 核心修复：定义 emit 的参数类型
const emit = defineEmits<{
  (e: 'update:modelValue', value: any[]): void
}>()
const cascaderProps = {
  multiple: true,
  checkStrictly: true,
  emitPath: false,
  expandTrigger: 'hover' as const
}
</script>

<!-- src/components/common/BioCascader.vue -->
<template>
  <div class="flex flex-col gap-2 min-w-[260px]"> <!-- 增加 min-w 确保宽度 -->
    <span class="text-[13px] font-bold text-muted-foreground tracking-widest ml-2 mb-1">
      {{ label }}
    </span>
    
    <!-- 关键：给包裹层一个明确的高度和宽度 -->
    <div class="h-10 w-full cursor-pointer">
      <el-cascader
        :model-value="modelValue"
        @update:model-value="(val: any[]) => emit('update:modelValue', val)"
        :options="options"
        :props="cascaderProps"
        placeholder="Please Select..."
        clearable
        collapse-tags
        class="w-full h-full"
      />
    </div>
  </div>
</template>

<style scoped>
/* 核心：强制覆盖 Element Plus 的默认高度和边框，对齐 Shadcn 风格 */
:deep(.el-input) {
  --el-input-height: 40px; /* 强制设为 40px */
}

:deep(.el-input__wrapper) {
  background-color: transparent !important;
  box-shadow: 0 0 0 1px hsl(var(--border)) inset !important; /* 使用 Shadcn 边框色 */
  border-radius: 8px !important;
  padding: 0 12px !important;
}

:deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px hsl(var(--primary) / 0.2) inset, 0 0 0 1px hsl(var(--primary)) inset !important;
}

/* 修复 Placeholder 颜色 */
:deep(.el-input__inner::placeholder) {
  color: hsl(var(--muted-foreground) / 0.6);
  font-size: 13px;
}
</style>

