<template>
  <!-- 使用 Tailwind 代替 .app，h-screen 确保全屏，bg-background 引用你的主题色 -->
  <div class="min-h-screen bg-background text-foreground">
    
    <div v-if="shouldShowRouterView" class="w-full h-full">
      <router-view />
    </div>

    <div v-else class="flex flex-col h-screen">
      <!-- NavMenu 稍后也要改成 TS 版 -->
      <NavMenu />
      
      <!-- 这里通常应该有一个 router-view 来渲染主体内容 -->
      <main class="flex-1 overflow-auto">
        <router-view />
      </main>
    </div>

  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useRoute } from 'vue-router';
import NavMenu from '@/components/NavMenu.vue'; // 使用 @ 别名

// 1. 显式定义 Options (如果需要)
defineOptions({
  name: "App"
});

const route = useRoute();

// 2. 路由计算属性 (加上布尔类型推导)
const shouldShowRouterView = computed<boolean>(() => {
  return route.path === "/structure";
});

// 3. 之前的 toRescue 方法可以在需要的地方引用
const toRescue = () => {
  window.open("https://beian.miit.gov.cn/", "_blank");
};
</script>

<style scoped>
/* 
  既然用了 Tailwind，这里基本可以清空。
  如果有一些极特殊的全局样式，建议放在 style.css 
*/
</style>

