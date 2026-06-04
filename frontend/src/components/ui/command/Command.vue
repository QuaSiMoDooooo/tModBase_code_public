<script setup lang="ts">
import { ComboboxRoot, ComboboxInput, ComboboxContent, ComboboxEmpty, ComboboxGroup, ComboboxItem } from 'radix-vue'
import { Search } from 'lucide-vue-next'
import { cn } from '@/lib/utils'

const props = defineProps<{ modelValue?: string[], placeholder?: string }>()
const emit = defineEmits(['update:modelValue', 'select'])
</script>

<template>
  <ComboboxRoot :model-value="modelValue" class="flex h-full w-full flex-col overflow-hidden rounded-md bg-popover text-popover-foreground">
    <div class="flex items-center border-b px-3">
      <Search class="mr-2 h-4 w-4 shrink-0 opacity-50" />
      <input
        class="flex h-10 w-full rounded-md bg-transparent py-3 text-sm outline-none placeholder:text-muted-foreground disabled:cursor-not-allowed disabled:opacity-50"
        :placeholder="placeholder"
      />
    </div>
    <ComboboxList class="max-h-[300px] overflow-y-auto overflow-x-hidden p-1">
      <slot />
    </ComboboxList>
  </ComboboxRoot>
</template>
