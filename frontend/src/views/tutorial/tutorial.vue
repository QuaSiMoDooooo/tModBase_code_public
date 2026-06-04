<template>
  <div class="p-6 bg-background min-h-screen space-y-6">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <h1 class="text-2xl font-black tracking-tight text-foreground" style="color: #182978">Tutorial</h1>
    </header>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="px-6 pt-5 pb-4 border-b border-border">
        <div class="flex flex-wrap gap-2">
          <button
            v-for="t in tabs"
            :key="t.key"
            type="button"
            class="h-9 px-3 rounded-md text-sm font-bold transition-colors border"
            :class="active === t.key ? 'bg-primary text-white border-primary' : 'bg-white text-[#182978] border-border hover:bg-accent'"
            @click="active = t.key"
          >
            {{ t.label }}
          </button>
        </div>
      </div>

      <div class="p-6 space-y-6">
        <div v-if="current?.text" class="text-[15px] leading-relaxed text-slate-700 whitespace-pre-line">
          {{ current.text }}
        </div>

        <div v-if="current?.images?.length" class="space-y-6">
          <div v-for="(img, idx) in current.images" :key="idx" class="rounded-xl border border-border overflow-hidden bg-white">
            <img :src="img.src" :alt="img.alt" class="w-full h-auto object-contain" />
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";

import dataset1 from "@/assets/tutorial/dataset1.png";
import dataset2 from "@/assets/tutorial/dataset2.png";
import trna1 from "@/assets/tutorial/trna1.png";
import trna2 from "@/assets/tutorial/trna2.png";
import trna3 from "@/assets/tutorial/trna3.png";
import trna4 from "@/assets/tutorial/trna4.png";
import mod1 from "@/assets/tutorial/mod1.jpg";
import mod2 from "@/assets/tutorial/mod2.jpg";
import enz1 from "@/assets/tutorial/enz1.png";
import enz2 from "@/assets/tutorial/enz2.png";
import enz3 from "@/assets/tutorial/enz3.png";
import mod2disease from "@/assets/tutorial/mod2disease.jpg";
import mod2tsrna from "@/assets/tutorial/mod2tsrna.png";
import mod2var from "@/assets/tutorial/mod2var.png";
import mod2compare from "@/assets/tutorial/mod2compare.jpg";
import mod2compare2 from "@/assets/tutorial/mod2compare2.jpg";
import position from "@/assets/tutorial/position.jpg";

type TutorialKey =
  | "dataset"
  | "trna"
  | "modification"
  | "enzyme"
  | "mod2disease"
  | "mod2tsrna"
  | "mod2var"
  | "mod2compare"
  | "position";

const tabs: Array<{ key: TutorialKey; label: string }> = [
  { key: "dataset", label: "Dataset" },
  { key: "trna", label: "tRNA" },
  { key: "modification", label: "Modification" },
  { key: "enzyme", label: "Enzyme" },
  { key: "mod2disease", label: "Mod2Disease" },
  { key: "mod2tsrna", label: "Mod2tsRNA" },
  { key: "mod2var", label: "Mod2Var" },
  { key: "mod2compare", label: "Mod2Compare" },
  { key: "position", label: "Position" },
];

const active = ref<TutorialKey>("dataset");

const content: Record<
  TutorialKey,
  { text?: string; images?: Array<{ src: string; alt: string }> }
> = {
  dataset: {
    text:
      'The "Dataset" provides detailed information on all sequencing datasets used in tModeBase, including four sequencing methods, multiple tissues or cells in two species. Users can browse specific information about each dataset, including the species of the sample, the source of the sample, the sequencing method, whether it was specially processed, and the specific GEO accession number in the summary table.\n\nThe "Dataset" provides a quick filter that allows the user to choose to view datasets for a specific species or sample; or for a particular sequencing method and its treatment. Users can click on the dataset of interest to go to the Dataset View page and browse the details.',
    images: [
      { src: dataset1, alt: "Dataset tutorial 1" },
      { src: dataset2, alt: "Dataset tutorial 2" },
    ],
  },
  trna: {
    images: [
      { src: trna1, alt: "tRNA tutorial 1" },
      { src: trna2, alt: "tRNA tutorial 2" },
      { src: trna3, alt: "tRNA tutorial 3" },
      { src: trna4, alt: "tRNA tutorial 4" },
    ],
  },
  modification: {
    images: [
      { src: mod1, alt: "Modification tutorial 1" },
      { src: mod2, alt: "Modification tutorial 2" },
    ],
  },
  enzyme: {
    images: [
      { src: enz1, alt: "Enzyme tutorial 1" },
      { src: enz2, alt: "Enzyme tutorial 2" },
      { src: enz3, alt: "Enzyme tutorial 3" },
    ],
  },
  mod2disease: {
    images: [{ src: mod2disease, alt: "Mod2Disease tutorial" }],
  },
  mod2tsrna: {
    images: [{ src: mod2tsrna, alt: "Mod2tsRNA tutorial" }],
  },
  mod2var: {
    images: [{ src: mod2var, alt: "Mod2Var tutorial" }],
  },
  mod2compare: {
    images: [
      { src: mod2compare, alt: "Mod2Compare tutorial"},
      { src: mod2compare2, alt: "Mod2Compare tutorial 2"}
    ]
  },
  position: {
    images: [{ src: position, alt: "Position tutorial" }],
  },
};

const current = computed(() => content[active.value]);
</script>
