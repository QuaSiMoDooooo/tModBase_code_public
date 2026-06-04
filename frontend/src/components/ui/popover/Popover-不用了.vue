<script setup lang="ts">
import { PopoverRoot, PopoverTrigger, PopoverContent, PopoverPortal, type PopoverContentProps, type PopoverRootEmits, type PopoverRootProps, useForwardPropsEmits } from 'radix-vue'
import { cn } from '@/lib/utils'

const props = defineProps<PopoverRootProps & { class?: string }>()
const emits = defineEmits<PopoverRootEmits>()
const forwarded = useForwardPropsEmits(props, emits)
</script>

<template>
  <PopoverRoot v-bind="props">
    <!-- 关键修复：必须用 PopoverTrigger 包裹触发区域 -->
    <PopoverTrigger as-child>
      <slot /> 
    </PopoverTrigger>
    <PopoverPortal>
      <PopoverContent
        align="start"
        :side-offset="4"
        :class="cn('z-50 w-72 rounded-xl border bg-popover p-4 text-popover-foreground shadow-xl outline-none animate-in fade-in zoom-in-95 data-[state=closed]:animate-out data-[state=closed]:fade-out data-[state=closed]:zoom-out-95', props.class)"
      >
        <slot name="content" />
      </PopoverContent>
    </PopoverPortal>
  </PopoverRoot>
</template>
