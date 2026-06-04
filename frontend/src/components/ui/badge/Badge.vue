<script setup lang="ts">
import { type HTMLAttributes } from 'vue'
import { cn } from '@/lib/utils'

interface BadgeProps {
  variant?: 'default' | 'secondary' | 'destructive' | 'outline' | 'info'
  class?: HTMLAttributes['class']
}

const props = withDefaults(defineProps<BadgeProps>(), {
  variant: 'default',
})

// 定义变体样式
// 2. 定义变体样式
const variants = {
  // 生物绿 (Primary)
  default: 'border-transparent bg-primary text-primary-foreground shadow',
  // 灰色 (更明显的灰色，不再是透明感)
  secondary: 'border-transparent bg-slate-200 text-slate-700 hover:bg-slate-300',
  // 红色 (Destructive)
  destructive: 'border-transparent bg-destructive text-destructive-foreground shadow',
  // 蓝色 (你要求的 untreated 颜色)
  info: 'border-transparent bg-[#6688CC] text-white shadow-sm hover:bg-[#5a7ab8]',
  // 边框色
  outline: 'text-foreground border-border bg-background',
}
</script>

<template>
  <div :class="cn('inline-flex items-center rounded-md border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2', variants[props.variant], props.class)">
    <slot />
  </div>
</template>
