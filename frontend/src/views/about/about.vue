<template>
  <div class="p-6 bg-background min-h-screen space-y-6">
    <header class="bg-white rounded-2xl shadow-sm border border-border p-6">
      <h1 class="text-2xl font-black tracking-tight text-foreground" style="color: #182978">About</h1>
    </header>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="p-6 space-y-3 text-[15px] leading-relaxed text-slate-700">
        <div class="font-bold text-foreground">tModBase</div>
        <div>
          tModBase is under constant maintenance and improvement. Any questions about the usage, comments or suggestions are
          appreciated.
        </div>
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="p-6 space-y-4">
        <div class="font-bold text-foreground text-lg">Contact us</div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div class="rounded-xl border border-border p-4 space-y-2">
            <div class="text-sm font-bold text-foreground">Email</div>
            <div class="space-y-1">
              <a class="text-primary font-bold hover:underline" href="mailto:zhengll33@mail.sysu.edu.cn">
                zhengll33@mail.sysu.edu.cn
              </a>
              <br>
              <span class="font-bold text-sforeground-500">  or  </span>
              <br>
              <a class="text-primary font-bold hover:underline" href="mailto:oryangjh7@mail.sysu.edu.cn">
                yangjh7@mail.sysu.edu.cn
              </a>
            </div>
          </div>
          <div class="rounded-xl border border-border p-4 space-y-2">
            <div class="text-sm font-bold text-foreground">Contacts</div>
            <div class="text-slate-700">Lingling Zheng</div>
            <div class="text-slate-700">Jian-Hua Yang</div>
          </div>
        </div>
        <div class="rounded-xl border border-border p-4">
          <div class="text-sm font-bold text-foreground mb-2">Address</div>
          <div class="text-slate-700">
            RNA Information Center, State Key Laboratory for Biocontrol, Sun Yat-sen University, Guangzhou 510275, P. R.
            China
          </div>
        </div>
      </div>
    </section>

    <section class="bg-white rounded-2xl shadow-sm border border-border overflow-hidden">
      <div class="p-6 space-y-5">
        <div class="font-bold text-foreground text-lg">Our Tools</div>
        <div class="text-[15px] leading-relaxed text-slate-700">
          In addition to tModBase, we have also developed several databases and softwares to investigate the biological
          functions and mechanisms of various RNA in biological processes.
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div v-for="item in tools" :key="item.name" class="rounded-xl border border-border p-4 space-y-3">
            <div class="h-10 flex items-center">
              <img v-if="item.logo" :src="item.logo" :alt="item.name" class="h-10 w-auto object-contain" />
            </div>
            <div class="font-black text-foreground">{{ item.name }}</div>
            <div class="text-sm text-slate-700 leading-relaxed">
              {{ item.desc }}
            </div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import rmBaseLogo from "@/assets/about/rmBaseLogo.png";
import chipbaseLogo from "@/assets/about/chipbase.png";
import deepbaseLogo from "@/assets/about/deepbase.png";
import starbaseLogo from "@/assets/about/starbase.png";
import dreambaseLogo from "@/assets/about/dreambase.png";
import colorcellsLogo from "@/assets/about/colorcells.png";
import tsrfunLogo from "@/assets/about/tsRFun.png";

const tools = [
  {
    name: "RMBase V2.0",
    logo: rmBaseLogo,
    desc: "Deciphering the Map of RNA Modifications from Epitranscriptome Sequencing Data. (Xuan et al. Nucleic Acids Res. 2018 Jan 4;46(D1):D327-34.)",
  },
  {
    name: "ChIPBase v2.0",
    logo: chipbaseLogo,
    desc: "Decoding transcriptional regulatory networks of non-coding RNAs and protein-coding genes from ChIP-seq data. (Zhou et al. Nucleic Acids Res. 2017 Jan 04;45(D1):D43-D50.)",
  },
  {
    name: "deepBase v3.0",
    logo: deepbaseLogo,
    desc: "Expression atlas and interactive analysis of ncRNAs from thousands of deep-sequencing data. (Xie et al. Nucleic Acids Res. 2020 Nov 11;gkaa1039.)",
  },
  {
    name: "ENCORI",
    logo: starbaseLogo,
    desc: "A database for exploring miRNA-mRNA and miRNA-ncRNA interaction maps from Argonaute and other RBP CLIP-Seq data. (Li et al. Nucleic Acids Res. 2014;42:D92-7.)",
  },
  {
    name: "dreamBase",
    logo: dreambaseLogo,
    desc: "DNA modification, RNA regulation and protein binding of expressed pseudogenes in human health and disease. (Zheng et al. Nucleic Acids Res. 2018 Jan 4;46(D1):D85-D91.)",
  },
  {
    name: "ColorCells",
    logo: colorcellsLogo,
    desc: "A database of expression, classification and functions of lncRNAs in single cells. (Zheng et al. Briefings in bioinformatics. 2020 Dec 14;bbaa325.)",
  },
  {
    name: "tsRFun",
    logo: tsrfunLogo,
    desc: "A comprehensive platform for decoding human tsRNA expression, functions and prognostic value by high-throughput small RNA-Seq and CLIP-Seq data.",
  },
];
</script>
