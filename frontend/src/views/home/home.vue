

<template>
  <!-- 使用 Tailwind 替换 .home-container -->
  <div class="space-y-8 px-4 md:px-10 py-6 max-w-7xl mx-auto">
    
    <!-- 标题部分 -->
    <header>
      <h1 class="text-4xl md:text-6xl font-bold text-primary tracking-tight">
        Welcome to tModBase!
      </h1>
    </header>

    <!-- 介绍卡片 -->
    <section class="rounded-xl border bg-card text-card-foreground shadow-sm p-6">
      <p class="text-base leading-relaxed text-justify text-muted-foreground">
        tRNA molecules contain abundant and dense modifications that affect tRNA structure, precise codon recognition, and tRNA fragment formation. tRNA modifications and related enzymes undergo dynamic changes under different conditions and are associated with a range of physiological and pathological processes. However, there is a lack of resource that can mine and analyze these dynamic tRNA modifications...
        <!-- 此处省略中间文本以保持简洁 -->
      </p>
    </section>

    <!-- 引用卡片 -->
    <section class="rounded-xl border bg-card text-card-foreground shadow-sm p-6">
      <h2 class="text-2xl font-semibold mb-4 flex items-center gap-2">
        How to cite:
      </h2>
      <div class="space-y-2">
        <a 
          href="https://academic.oup.com/nar/article/51/D1/D315/6835363"
          target="_blank"
          class="group text-lg font-medium text-blue-600 hover:text-blue-800 transition-colors flex items-center gap-1 w-fit"
        >
          tModBase: deciphering the landscape of tRNA modifications and their dynamic changes from epitranscriptome data
          <ArrowUpRight class="w-4 h-4 transition-transform group-hover:-translate-y-1 group-hover:translate-x-1" />
        </a>
        <p class="text-sm text-muted-foreground">
          Hao-Tian Lei, Zhang-Hao Wang, Bin Li, Yang Sun, Shi-Qiang Mei, Jian-Hua Yang, Liang-Hu Qu, Ling-Ling Zheng
        </p>
      </div>
    </section>

    <!-- 图谱展示部分 -->
    <section class="rounded-xl border bg-card text-card-foreground shadow-sm overflow-hidden">
      <div class="px-6 py-4 border-b flex items-center gap-2 font-semibold text-primary bg-muted/20">
        <Filter class="w-5 h-5" />
        <span>Human tRNA Modification Map</span>
      </div>
      <div class="p-6">
        <ConceptMap />
      </div>
    </section>

    <!-- 备用图片 (隐藏状态) -->
    <div v-show="false" class="mt-4">
      <img :src="mainImg" class="rounded-lg shadow" alt="main image" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
// 1. 换成 Lucide 图标
import { ArrowUpRight, Filter } from 'lucide-vue-next'; 
import mainImg from "@/assets/img/main.jpg";
// 2. 引入 ConceptMap (如果它还是 JS，会报 any 警告，暂时忽略)
import ConceptMap from "@/components/ConceptMap.vue";

const toURL = (url: string) => {
  window.open(url, "_blank");
};
</script>


<style scoped>
/* 
  有了 Tailwind，这里几乎不需要写任何 CSS。
  max-w-7xl 确保了大屏幕上内容不会拉得太开，
  text-primary 自动引用了你 style.css 里的颜色。
*/
</style>
