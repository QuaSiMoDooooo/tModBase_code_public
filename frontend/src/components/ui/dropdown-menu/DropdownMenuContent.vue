<template>
  <DropdownMenuPortal>
    <DropdownMenuContent
      v-bind="props"
      :class="cn(
        'z-[100] min-w-[8rem] overflow-hidden rounded-md border bg-white p-1 text-popover-foreground shadow-md',
        props.class
      )"
    >
      <slot />
    </DropdownMenuContent>
  </DropdownMenuPortal>
</template>

<script setup lang="ts">
import { DropdownMenuContent, type DropdownMenuContentProps, DropdownMenuPortal } from 'radix-vue'
import { cn } from '@/lib/utils' // 确保你有这个工具函数

const props = defineProps<DropdownMenuContentProps & { class?: string }>()
</script>