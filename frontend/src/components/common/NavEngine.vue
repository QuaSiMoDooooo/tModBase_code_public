<template>
    <nav :class="cn('sticky top-0 z-50 w-full border-b border-border bg-background/95 backdrop-blur', props.class)">
            <!-- 1. Slot: Logo 区域 (高度自定义) -->
        <slot name="logo" />

        <!-- 2. 动态渲染菜单 -->
        <div class="hidden lg:flex gap-1 text-base font-semibold ">
        <component 
            :is="props.renderItem" 
            v-for="item in menuItems" 
            :key="item.id"
            :data="item"
            :active="activePath === item.path"
            @click="navigateTo(item.path)"
        />
        </div>

        <!-- 3. Slot: 右侧工具栏 (主题切换、用户头像) -->
    <slot name="actions" />
    </nav> 
</template>


<script setup lang="ts">
import type { MenuItem } from "@/config/menu";
import { useNavigation } from "@/hooks/useNavigation";
import { cn } from "@/lib/utils";

const props = defineProps<{
  menuItems: MenuItem[];
  renderItem?: any; // 支持传入不同的渲染样式
  class?: string;
}>();

const { activePath, navigateTo } = useNavigation(props.menuItems);
</script>
