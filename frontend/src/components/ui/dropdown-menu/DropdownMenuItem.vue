<template>
  <DropdownMenuItem
    v-bind="props"
    :class="cn('relative flex cursor-default select-none items-center rounded-sm px-2 py-1.5 text-sm outline-none transition-colors focus:bg-accent focus:text-accent-foreground data-[disabled]:pointer-events-none data-[disabled]:opacity-50', props.class)"
  >
    <slot />
  </DropdownMenuItem>
</template>

<script setup lang="ts">
import { DropdownMenuItem, type DropdownMenuItemProps } from 'radix-vue'
import { cn } from '@/lib/utils'
import type { HTMLAttributes } from 'vue';

const props = defineProps<DropdownMenuItemProps & { class?: HTMLAttributes['class'] }>()
</script>

<!-- 💡 为什么会报错？在普通的 JS 环境下，Vue 会自动处理 :class。但在 TS + 严格模式 下，如果你在 defineProps 里写了 class?: string，TS 就会死磕到底，不允许你传入 { 'a': true } 这种对象。使用 HTMLAttributes['class'] 是最标准的做法，它涵盖了字符串、对象和数组。 -->