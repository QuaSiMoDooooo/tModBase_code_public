<template>
  <div class="flex flex-col gap-10 p-6 bg-background">
    <!-- 控制面板 -->
    <div class="flex flex-col lg:flex-row items-start justify-between gap-6">
      <div class="flex flex-wrap items-end gap-12">
        
        <!-- 组 A: Cellular Localization -->
        <div class="flex flex-col gap-3">
          <span class="text-[14px] font-semibold text-slate-600">Cellular Localization:</span>
          <RadioGroup v-model="cyOrMt" class="flex -space-x-px">
            <div class="relative flex items-center">
              <RadioGroupItem value="cytoplasmic" id="cy" class="sr-only" />
              <Label 
                for="cy" 
                @click="cyOrMt = 'cytoplasmic'" 
                :class="`
                  ${cyOrMt === 'cytoplasmic' ? 'bg-primary text-primary-foreground border-primary z-10' : 'bg-background text-slate-500 border-border hover:bg-slate-50'}
                  px-6 py-2 rounded-l-md border cursor-pointer text-sm font-bold transition-all min-w-[120px] text-center block
                `"
              >
                Cytoplasmic
              </Label>
            </div>
            <div class="relative flex items-center">
              <RadioGroupItem value="mitochondrial" id="mt" class="sr-only" />
              <Label 
                for="mt" 
                @click="cyOrMt = 'mitochondrial'"
                :class="`
                  ${cyOrMt === 'mitochondrial' ? 'bg-primary text-primary-foreground border-primary z-10' : 'bg-background text-slate-500 border-border hover:bg-slate-50'}
                  px-6 py-2 rounded-r-md border cursor-pointer text-sm font-bold transition-all min-w-[120px] text-center block
                `"
              >
                Mitochondrial
              </Label>
            </div>
          </RadioGroup>
        </div>

        <!-- 组 B: Modification or Enzyme -->
        <div class="flex flex-col gap-3">
          <span class="text-[14px] font-semibold text-slate-600">Modification or Enzyme:</span>
          <div class="flex items-center gap-4">
            <RadioGroup v-model="modOrEnz" class="flex -space-x-px">
              <div class="relative flex items-center">
                <RadioGroupItem value="modification" id="mod" class="sr-only" />
                <Label for="mod" @click="modOrEnz = 'modification'"
                  :class="`${modOrEnz === 'modification' ? 'bg-primary text-primary-foreground border-primary z-10' : 'bg-background text-slate-500 border-border'} px-6 py-2 rounded-l-md border cursor-pointer text-sm font-bold transition-all min-w-[120px] text-center block`"
                >
                  Modification
                </Label>
              </div>
              <div class="relative flex items-center">
                <RadioGroupItem value="enzyme" id="enz" class="sr-only" />
                <Label for="enz" @click="modOrEnz = 'enzyme'"
                  :class="`${modOrEnz === 'enzyme' ? 'bg-primary text-primary-foreground border-primary z-10' : 'bg-background text-slate-500 border-border'} px-6 py-2 rounded-r-md border cursor-pointer text-sm font-bold transition-all min-w-[120px] text-center block`"
                >
                  Enzyme
                </Label>
              </div>
            </RadioGroup>
            <button @click="downloadSvg" class="px-6 py-2 bg-primary text-primary-foreground rounded-md font-bold shadow-sm hover:opacity-90">
              Save SVG
            </button>
          </div>
        </div>
      </div>

      <!-- 右侧图例: 点击 Enzyme 显示 -->
      <div v-show="modOrEnz === 'enzyme'" class="w-full lg:w-64">
        <Card class="border-border/50 shadow-sm">
          <CardHeader class="p-4 pb-2 border-b border-border/50 bg-slate-50/50">
            <CardTitle class="text-[13px] font-bold text-slate-700">Enzyme Type</CardTitle>
          </CardHeader>
          <CardContent class="p-4 flex flex-col gap-3">
            <div class="flex items-center gap-3 text-[13px] font-medium text-slate-600">
              <PenTool class="w-4 h-4 text-primary" /> <span>Writer</span>
            </div>
            <div class="flex items-center gap-3 text-[13px] font-medium text-slate-600">
              <Eraser class="w-4 h-4 text-accent" /> <span>Eraser</span>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>

    <!-- D3 渲染容器 -->
    <div class="w-full flex justify-center py-6">
      <div ref="chartRef" class="w-full max-w-[1100px] aspect-square bg-white rounded-2xl shadow-inner border border-border/20 px-12" />
    </div>
  </div>
</template>





<script setup lang="ts">
import { ref, onMounted, watch, nextTick } from 'vue';
import { useRouter } from 'vue-router';
import * as d3 from 'd3-v7'; // 建议使用标准别名
import { PenTool, Eraser } from 'lucide-vue-next';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group'; // 需下载组件
import { Label } from '@/components/ui/label';

// 1. 导入数据
import { dataCyMod, dataMtMod, dataCyEnz, dataMtEnz } from '@/utils/d3homeData';

const router = useRouter();
const chartRef = ref<HTMLElement | null>(null);

// 状态管理
const cyOrMt = ref("cytoplasmic");
const modOrEnz = ref("modification");

// 2. 核心配置常量 (抽离)
const CONFIG = {
  CANVAS_SIZE: 960,
  RADIUS: 390,
  // 颜色改为从 CSS 变量读取的函数，实现主题联动
  getThemeColor: (index: number) => {
    const colors = ['--chart-1', '--chart-2', '--chart-6', '--chart-7', '--chart-5'];
    return `hsl(var(${colors[index]}))`;
  }
};

// 坐标数据保持不变 (建议移至 constants/coords.ts)
// 
const innerX = [263,263,263,263,263,263,263,263,247,226,200,173,146,120,102,81,57,33,16,10,16,32,56,80,102,120,146,173,200,222,236,236,236,236,236,225,220,234,259,282,297,291,282,282,282,282,282,281,308,336,348,333,328,355,382,409,437,461,485,507,518,507,484,461,437,409,382,355,328,309,309,309,309,309,309,309,309];
const innerY = [10,37,64,91,118,144,172,198,221,240,253,253,253,253,236,223,221,230,248,273,300,318,327,325,312,298,298,298,298,314,335,362,388,416,441,463,487,509,521,511,488,464,441,416,388,362,335,310,319,329,306,286,260,260,260,260,260,271,276,261,236,213,199,205,214,214,214,214,214,198,172,144,118,91,64,37,10];


// 1. 定义节点和连线的接口
interface ChartNode {
  id: string;
  name: string;
  relN: string[]; // 显式声明为字符串数组，防止被推导为 never[]
  relL: string[];
  posX?: number;
  posY?: number;
  x?: number;
  y?: number;
}

interface ChartLink {
  id: string;
  inner: ChartNode;
  outer: ChartNode;
}



// --- 3. D3 绘图逻辑重构 ---
const draw = (data: any[]) => {
  if (!chartRef.value || !data?.length) return;
  
  const container = d3.select(chartRef.value);

    // 核心修复 1: 彻底清空容器，防止旧图叠加
  container.selectAll("*").remove();
  if (!data || data.length === 0) return;

  container.selectAll("svg").remove();

  const svg = container.append("svg")
    .attr("viewBox", `0 0 ${CONFIG.CANVAS_SIZE} ${CONFIG.CANVAS_SIZE}`)
    .attr("class", "w-full h-auto overflow-visible")
    .append("g")
    .attr("transform", `translate(${CONFIG.CANVAS_SIZE / 2}, ${CONFIG.CANVAS_SIZE / 2})`);


  // --- 绘制逻辑优化 ---
      //构建了两种节点（内部节点和外部节点）以及它们之间的连接关系。
// 这种结构通常用于绘制 弦图 (Chord Diagram)、分层边捆绑 (Edge Bundling) 或 二分图 (Bipartite Graph
  // 2. 数据转换逻辑 (保持双向关联)

  // 2. 在数据处理逻辑中使用
  const innerNodes: ChartNode[] = [];
  const links: ChartLink[] = [];
  const outerMap = new Map<string, ChartNode>();
  let oSeed = 0;

  data.forEach((d) => {
    if (!d) return;
    // 遍历 data 的每一项，取 d[0]（通常是类别名或主项名称）作为内部节点
    // relN (Related Nodes): 存储与该节点相连的所有节点 ID
    // relL (Related Links): 存储与该节点相连的所有连线 ID
    const iNode: ChartNode = { id: `i${innerNodes.length}`, name: d[0], relN: [], relL: [] };
    iNode.relN.push(iNode.id); // 把自己加入关联节点列表
    innerNodes.push(iNode);
    // 
    // console.log("iNode-----", iNode)

    //这里建立了一个网络拓扑。每个节点（无论内外）都清晰地知道：
    // 我连接了哪些节点 (relN)。
    // 我通过哪些线连接的 (relL)
    // 冗余信息存储：代码在节点内部存储了 relN 和 relL。这在 D3 交互中非常有用。例如：当你鼠标悬停在某个节点上时，你可以瞬间找到所有关联的节点和线，并给它们加高亮效果，而不需要重新遍历整个 links 数组。
    // ID 设计：内部节点以 i 开头，外部以 o 开头，连线以 l 开头。这种前缀设计让调试和 DOM 查找非常直观
    // 取 d[1] 作为外部关联项。
    // 使用 outerMap 确保同一个名称的外部节点只会被创建一次（例如：如果多个内部节点都指向“模块A”，“模块A”在 outerMap 中只会有一个实例
    const mods = Array.isArray(d[1]) ? d[1] : [d[1]];
    mods.forEach(mName => {
      if (!outerMap.has(mName)) {
        //// 如果这个外部节点还没出现过，就新建一个
        outerMap.set(mName, { id: `o${oSeed++}`, name: mName, relN: [], relL: [] });
      }

      const oNode = outerMap.get(mName);
      // 2. 告诉 TS：我确定 oNode 不是 undefined (加上感叹号)
      const lId = `l-${iNode.id}-${oNode!.id}`;  // 唯一的连线 ID
      const lObj = { id: lId, inner: iNode, outer: oNode! }; // 这里也要加，因为你的 Links 接口定义中 outer 不是可选的
      links.push(lObj);
      // 双向绑定：让节点知道自己连着谁，连着哪条线
      iNode.relN.push(oNode!.id); iNode.relL.push(lId); // 内部节点记录外部节点
      oNode!.relN.push(iNode.id); oNode!.relL.push(lId); // 外部节点记录内部节点
    });
  });
    /*
    [9,["m1G","m1A"]],
    InnerNodes: [{ id: "i0", name: "9", relN: ["i0", "o0", "o1"], ... }]
    OuterNodes (in Map):
        "m1G" -> { id: "o0", name: "m1G", relN: ["i0"], ... }
        "m1A" -> { id: "o1", name: "m1A", relN: ["i0"], ... }
     relL (Related Links):
        0: "l-i0-o0"（连接 i0 和 o0 的线 ID）
  */

  const outerList = Array.from(outerMap.values());
  const sortedOuter: any[] = [];
    //一步非常有意思。它不是简单的 1, 2, 3 顺次排列，而是交替排列：
    // 如果索引 i 是偶数，放到数组前面 (unshift)。
    // 如果索引 i 是奇数，放到数组后面 (push)。
    // 为什么要这么做？
    // 这种操作通常是为了让数据在视觉上从中点向两侧扩散排列。如果你的 outerList 是按某种权重排序的，这样处理后，最重要的节点会出现在圆环的顶部（或底部），次要的节点均匀分布在两侧，避免了视觉上的“头重脚轻”
//   outerList.forEach((d, i) => i % 2 ? sortedOuter.unshift(d) : sortedOuter.push(d));
  outerList.forEach((d, i) => {
    switch (i % 3) {
        case 0:
        // 当 i 是 3的倍数时 (0, 3, 6...)
        sortedOuter.unshift(d);
        break;
        case 1:
        // 当余数为 1 时 (1, 4, 7...)
        sortedOuter.push(d)
        break;
        case 2:
        // 当余数为 2 时 (2, 5, 8...)
        sortedOuter.push(d)
        break;
    }
  });
    // 3. 核心坐标映射
  // 外圈角度：D3 默认 0度在右侧，我们需要减去 90度让起始点在顶部
  const mid = sortedOuter.length/2.0;
  const scaleAngle = d3.scaleLinear()
    .domain([0, mid, mid, sortedOuter.length]) // 输入：节点在数组中的索引位置
    .range([15, 170, 190, 355]); // 输出：对应的圆周角度 (0-360度)

    //极坐标参数化存储 (d.x 和 d.y)
    // canvas_x = radius * cos(angle)
    // canvas_y = radius * sin(angle)
    // 真正画到 SVG 上，你之后一定还会看到一段坐标转换公式
  sortedOuter.forEach((d, i) => {
    d.x = scaleAngle(i); // 这里的 x 代表角度 (0-360)
    d.y = CONFIG.RADIUS;        // 这里的 y 代表半径
  });

  // 内圈坐标：保持原始结构，通过缩放撑满中心区域
  // 这说明原始的 innerX/Y 数据可能是基于一个以 (265, 265) 为左上角的局部坐标系。通过减去 265，将坐标原点移回到了这些点的中心
  innerNodes.forEach((d, i) => {
    d.posX = (innerX[i] - 265) * 1.3; 
    d.posY = (innerY[i] - 265) * 1.3;
  });


  // 4. 路径生成器：修正极坐标偏移
  // 处理 SVG 极坐标时最重要的一步：
    // - 90：在数学中，
    //  指向右侧（3点钟方向）。但在可视化中，我们通常希望 
    //  在顶部（12点钟方向）。减去 90 度实现了这个顺时针旋转。
    // / 180 * Math.PI：将角度（Degree）转换为浏览器需要的弧度（Radian
  const projectX = (angle: any) => ((angle - 90) / 180 * Math.PI);

  // 贝塞尔曲线路径
    //二次贝塞尔曲线指令：
    // M${x1},${y1}：Move to。画笔移动到外圈节点。
    // Q${cx},${cy}：Quadratic Bézier。定义控制点。
    // ${x2},${y2}：结束点，即内部节点的坐标
  const getPath = (d: any) => {
    const rad = projectX(d.outer.x);
    // 外圈终点 (直角坐标)
    const x1 = d.outer.y * Math.cos(rad);
    const y1 = d.outer.y * Math.sin(rad);
    // 内圈起点 (直接使用 posX/posY)
    const x2 = d.inner.posX;
    const y2 = d.inner.posY;
    
    // 控制点设在圆心方向，形成向心弧度
    // 线条会从外圈出发，像被圆心“吸引”一样向内弯曲，然后在接近圆心时划向内部节点。这种向心弧度能让复杂的图表看起来更有秩序，呈现出一种“边捆绑”的视觉美感
    const cx = x1 * 0.35;
    const cy = y1 * 0.35;
    return `M${x1},${y1} Q${cx},${cy} ${x2},${y2}`;
  };
  // 5. 交互高亮函数
  // 实现了数据可视化中非常关键的**关联高亮（Linked Highlighting）**功能。它的核心逻辑是：当用户与某个节点交互时，利用之前在数据处理阶段存好的“关联清单”（relN 和 relL），瞬间找到并激活所有相关的元素
  // e event 浏览器的原生事件对象（如 mouseover,
  // d (data): 当前被操作节点的数据对象. 
  // isActive (boolean): 一个开关。true 表示鼠标进入（高亮），false 表示鼠标离开（恢复原状）
   //在数据准备阶段做的**“空间换时间”**：
    // 你没有在鼠标移入时去遍历成千上万条线来判断“谁连着这个点”。
    // 你直接读取了 d.relL 这个预先算好的“快捷清单”。
    // 这在大数据量（几千个点、几万条线）的情况下能保证交互极其流畅，没有卡顿
    //nodes.on("mouseover", (e, d) => setHighlight(e, d, true))
    //  .on("mouseout", (e, d) => setHighlight(e, d, false));
  const setHighlight = (e: any, d: any, isActive: any) => { 
    // 处理关联的点
    //通过 ID 选择器直接定位元素。例如，如果 d.id 是 i0，那么 relN 里的 o0 就会被选中。
    // 视觉反馈：通过 classed('is-active', true)，
    // 你可以配合 CSS 来改变节点的颜色或大小
    d.relN.forEach( (id: any) => {
        //ID 的唯一性：这段代码极其依赖于你在创建元素时是否给它们加上了正确的 id（例如：.attr("id", d => d.id)）。
        // 命名约定：文字标签的 ID 必须是以节点 ID 结尾并加上 -txt 后缀（如 i0-txt），否则 d3.select 会找不到目标
        // 1. 给节点元素切换 CSS 类名 'is-active'
        // # 是html中的ID选择器
        //'#' + id 的结果就是字符串 "#i0"。
        // d3v7.select("#i0") 会在整个网页中寻找那个写着 <g id="i0"> 或 <circle id="i0"> 的元素
      d3.select('#' + id).classed('is-active', isActive);
      // 2. 给对应的文字标签切换加粗效果
      d3.select('#' + id + '-txt').style("font-weight", isActive ? 'bold' : 'normal');
    });
    d.relL.forEach((id: any) => {
      d3.select('#' + id)
        .style('stroke-width', isActive ? '5px' : '1.2px') // 线条加粗
        .style('opacity', isActive ? 1 : 0.4); // 改变透明度
    });
  };

  // 6. 绘图执行
  // (1) 连线层
  // 标准的 “数据绑定（Data Join）” 流程，负责将 links 数组中的每一条逻辑连接转化为 SVG 画布上的物理线条
  // svg.append('g'): 创建一个专门存放连线的“集装箱”。
    // .selectAll("path"): 在这个组里声明我们要画的东西是 path（路径）。
    // .data(links): 核心步骤。将之前处理好的 links 数组绑定到这些 path 占位符上。
    // .enter().append('path'): 针对数组里的每一个对象，真正创建一个 <path> 标签插入到 DOM 中
  svg.append('g').selectAll("path").data(links).enter().append('path')
    .attr('class', 'link-path').attr('id', d => d.id).attr("d", getPath)
    .attr('stroke', d => getCircleColor(d.inner.name)).attr('fill', 'none')
    .attr('stroke-width', '1.6px').attr('opacity', 0.6);

  // (2) 外圈节点 (修饰/酶)
    //里创建了一个组中组。每个外部节点（如“模块A”）都有自己独立的一个 <g> 容器。
    // 为什么要给每个节点一个 g？ 因为一个节点通常包含多个元素（比如一个圆点 + 一个文字标签）。把它们放进一个组里，可以统一移动位置
    // D3.js 极坐标布局（Circular Layout）中最具技巧性的部分。它不仅定位了节点
    // 容器建立”、“几何定位” 和 “文字镜像处理

    // rotate(-60) (即 30 - 90)举例
    // 当你对 <g> 应用 rotate(-60) 时，你不是在旋转里面的圆点，而是在旋转这个容器的整个坐标轴。
    // 现在，这个容器的 X 轴不再水平向右，而是指向了 1点钟方向
    //           / X' (轴线旋转到了1点钟方向)
    //          /
    // -------(0,0)------- 
    //        /
    //       /
    // 所有的 translate 都是相对于当前的 X 轴进行的。
    // 因为 X 轴现在指向 1 点钟方向，所以 translate(100, 0) 意味着：“沿着我现在的 X 轴，向前走 100 步”
    // 结果：节点自动落在圆周上
    // 由于每个节点的 d.x（角度）不同，它们的 X 轴旋转方向就不同。
    // 角度为 
    // 的点，轴指向正上方，走 RADIUS 步，落在 12 点钟位置。
    // 角度为 
    // 的点，轴指向正右侧，走 RADIUS 步，落在 3 点钟位置
    // 为什么 不用
    // .attr("cx", d => RADIUS * Math.cos(d.x))
    // .attr("cy", d => RADIUS * Math.sin(d.x))
    // 这种写法虽然直观，但有两个缺点：
    // 文字处理麻烦：如果你想让文字顺着圆周切线排列，你还得另外算文字的旋转角度。
    // 嵌套失效：如果你想在圆点旁边加一个“向外辐射”的小图标，你又要算一套复杂的三角函数。
    // 而使用 rotate...translate 的写法：
    // 你把容器推到位置后，容器内部的坐标系已经自动对齐了圆心的径向。此时你在容器里写 append("text").attr("dx", 10)，文字就自动向圆外偏移了，完全不需要管它是在圆的哪个位置

    // 形象的比喻
    // 想象你站在操场中心：
    // rotate：原地转身，面向某个方向（比如东北方）。
    // translate：闭着眼向前走 10 米。
    // 结果：你就站在了圆周上。
    // 这种“面向哪就往哪走”的逻辑，在 D3 的圆形图表中被广泛称为 “径向坐标映射

  const oG = svg.append('g').selectAll("g").data(sortedOuter).enter().append("g")
    .attr("class", "outer-node-group")
    .attr("transform", d => `rotate(${d.x - 90}) translate(${d.y}, 0)`)
    .on("mouseenter", (e, d) => setHighlight(e, d, true))
    .on("mouseleave", (e, d) => setHighlight(e, d, false))
    .on("click", (e, d) => {
        const type = modOrEnz.value === 'modification' ? 'modification' : 'enzyme';
        router.push({ path: `/${type}-view`, query: { name: d.name } });
    });


  if (modOrEnz.value === 'modification') {
    // 模式1：显示蓝色圆环
      // 由于圆点是 oG 的子元素，它会自动继承父级 g 的位置，直接出现在圆周上
    oG.append("circle").attr("id", d => d.id).attr("r", 6).attr("fill", "hsl(var(--background))").attr("stroke", "hsl(var(--primary))");
  } else {

    // Enzyme 模式：创建图标容器
    const iconG = oG.append("g")
        .attr("transform", "translate(-12, -12) scale(1.0)")

    iconG.each(function(d){
        const parent = d3.select(this);
        const isEraser = ['FTO', 'ALKBH1', 'ALKBH3'].includes(d.name);

        if (isEraser) {
            // --- 绘制你上传图片样式的橡皮擦 ---
            const eraserGroup = parent.append("g").attr("transform", "rotate(-40 12 12)");
            
            // 1. 白色主体 (带圆角)
            eraserGroup.append("rect")
                .attr("x", 2).attr("y", 6).attr("width", 20).attr("height", 12).attr("rx", 4)
                .attr("fill", "#fff").attr("stroke", "#333").attr("stroke-width", 1.5);
            
            // 2. 蓝色封套
            eraserGroup.append("rect")
                .attr("x", 7).attr("y", 6).attr("width", 10).attr("height", 12)
                .attr("fill", "#4dabff").attr("stroke", "#333").attr("stroke-width", 1.5);
            
            // 3. 封套上的白色装饰线条
            [9, 11, 13].forEach(yPos => {
                eraserGroup.append("line")
                    .attr("x1", 8).attr("y1", yPos).attr("x2", 16).attr("y2", yPos)
                    .attr("stroke", "#fff").attr("stroke-width", 1);
            });

        } else {
            // --- 绘制 Writer (保持之前的钢笔图标) ---
            parent.append("path")
                .attr("d", WRITER_PATH)
                .attr("fill", "hsl(var(--primary))");
        }
    }) 

  }
  // (2) 使用 each 进行精细化渲染（将原本的 if/else 移入内部）
  // oG.each(function(d) {
  //   const parent = d3.select(this);
    
  //   // 模式 A：修饰模式 -> 画圆圈
  //   if (modOrEnz.value === 'modification') {
  //     parent.append("circle")
  //       .attr("id", d.id)
  //       .attr("r", 6)
  //       .attr("fill", "hsl(var(--background))")
  //       .attr("stroke", "hsl(var(--primary))") // 关联主题色
  //       .attr("stroke-width", 2);
  //   } 
  //   // 模式 B：酶模式 -> 画图标
  //   else {
  //     const isEraser = ['FTO', 'ALKBH1', 'ALKBH3'].includes(d.name);
  //     // 偏移容器，让图标居中
  //     const iconG = parent.append("g").attr("transform", "translate(-12, -12)");

  //     if (isEraser) {
  //       // 绘制橡皮擦 (保留你原本的所有 rect 和 line 结构)
  //       const g = iconG.append("g").attr("transform", "rotate(-40 12 12)");
  //       g.append("rect").attr("x", 2).attr("y", 6).attr("width", 20).attr("height", 12).attr("rx", 4)
  //       .attr("fill", "#fff").attr("stroke", "#333").attr("stroke-width", 1.5);
  //       g.append("rect").attr("x", 7).attr("y", 6).attr("width", 10).attr("height", 12)
  //       .attr("fill", "hsl(var(--accent))"); // 封套颜色随主题变
  //       [9, 11, 13].forEach(y => {
  //         g.append("line").attr("x1", 8).attr("y1", y).attr("x2", 16).attr("y2", y).attr("stroke", "#fff");
  //       });
  //     } else {
  //       // 绘制钢笔 (Writer)
  //       iconG.append("path")
  //         .attr("d", WRITER_PATH)
  //         .attr("fill", "hsl(var(--primary))"); // 钢笔颜色随主题变
  //     }
  //   }
  // });


  // 文字样式适配主题
  oG.append("text")
    .attr("id", d => d.id + '-txt')
    .attr("dy", ".35em")
    .attr("dx", function(d) { return d.x < 180 ? "1em" :"-1em"; })
    .attr("text-anchor", function(d) { return d.x < 180 ? "start" : "end"; })
    .attr("transform", function(d) { return d.x < 180 ? "translate(8)" : "rotate(180) translate(-8)"; })
    .html(d => {
        return modOrEnz.value === 'enzyme' ? d.name : modification2SupOrSubForD3(d.name);
    })
    .style("font-size", "15px")
    .style("cursor", "pointer")
    // .style("fill", 'hsl(var(--primary))')
    .style("font-weight", "500");

  // (3) 内圈节点 (tRNA 位点)
  const iG = svg.append('g').selectAll("g").data(innerNodes).enter().append("g")
    .attr("transform", d => `translate(${d.posX}, ${d.posY})`)
    .on("mouseenter", (e, d) => setHighlight(e, d, true))
    .on("mouseleave", (e, d) => setHighlight(e, d, false));

  iG.append("circle").attr("id", d => d.id).attr("r", 16)
    .attr("fill", d => getCircleColor(d.name)).attr("stroke", "#333").attr("stroke-width", "1px");
    
  iG.append("text").attr("id", d => d.id + '-txt')
    .attr("text-anchor", "middle").attr("dy", "0.35em")
    .text(d => d.name)
    .style("font-size", "12px")
    .style("fill", d => getTextColor(d.name)).style("pointer-events", "none");
};


// Writer
const WRITER_PATH = "M3 17.25V21H6.75L17.81 9.94L14.06 6.19L3 17.25ZM20.71 7.04C21.1 6.65 21.1 6.02 20.71 5.63L18.37 3.29C17.98 2.9 17.35 2.9 16.96 3.29L15.13 5.12L18.88 8.87L20.71 7.04Z";

// 获取内圈圆圈内的文字颜色
const getTextColor = (name: any) => {
  const n = String(name);
  // T-Arm 区域 (49-65位) 通常背景色较浅，使用黑色文字
  const blackTextNodes = [
    "27","28","29","30","31","32","33","34","35","36","37","38","39","40","41","42","43","49","50","51","52","53","54","55","56","57","58","59","60","61","62","63","64","65"
  ];
  
  return blackTextNodes.includes(n) ? "#000000" : "#FFFFFF";
};

// --- 工具函数 ---
const getCircleColor = (name: any) => {
  // 核心：全部转为字符串进行匹配，防止 34 !== "34" 的问题
  const n = String(name); 
  
  const acceptorArm = ["1","2","3","4","5","6","7","66","67","68","69","70","71","72","73"];
  const dArm = ["10","11","12","13","14","15","16","17","17a","18","19","20","20a","20b","21","22","23","24","25"];
  const anticodonArm = ["27","28","29","30","31","32","33","34","35","36","37","38","39","40","41","42","43"];
  const variableArm = ["44","45","46","47","48"];
  const tArm = ["49","50","51","52","53","54","55","56","57","58","59","60","61","62","63","64","65"];

  // 2. 调用 CONFIG.getThemeColor 获取对应的 CSS 变量颜色
  // 这样返回的是 "hsl(var(--chart-1))" 这种字符串，D3 能直接识别
  if (acceptorArm.includes(n)) return CONFIG.getThemeColor(0); 
  if (dArm.includes(n)) return CONFIG.getThemeColor(1);
  if (anticodonArm.includes(n)) return CONFIG.getThemeColor(2);
  if (variableArm.includes(n)) return CONFIG.getThemeColor(3);
  if (tArm.includes(n)) return CONFIG.getThemeColor(4);
  
  // 3. 默认色建议也使用 HSL 变量或基础 muted 颜色
  return 'hsl(var(--muted-foreground))';
};


// 4. 生命周期与监听
// 核心修复 3: 响应式驱动函数
const update = async () => {
  await nextTick(); // 等待 Vue 完成状态变更
  
  // 动态构建映射，确保获取的是最新引用
  const dataMap: Record<string, any[]> = {
    "cytoplasmic_modification": dataCyMod,
    "cytoplasmic_enzyme": dataCyEnz,
    "mitochondrial_modification": dataMtMod,
    "mitochondrial_enzyme": dataMtEnz
  };

  const currentKey = `${cyOrMt.value}_${modOrEnz.value}`;
  console.log("Rendering mode:", currentKey); // 检查点击后控制台是否打印
  draw(dataMap[currentKey] || []);
};

watch([cyOrMt, modOrEnz], update);
onMounted(update);

// 下载功能
const downloadSvg = () => {
  const node: any = d3.select(chartRef.value).select("svg").node();
  const xml = new XMLSerializer().serializeToString(node);
  const blob = new Blob([xml], { type: "image/svg+xml" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `tModBase_Map_${cyOrMt.value}.svg`;
  link.click();
};


function modification2SupOrSubForD3(text: any) {
  // 这个函数用来将文本的修饰名称格式化为有上下标的形式，用于d3的text标签
  // 除此之外还转化特殊符号，例如Y→ψ和tau→τ
  let f = function ($1: any) {
    return $1.replace(",", "").replaceAll("per", "b");
  }
  let reg1 = new RegExp("[0-9]+", 'g');
  let reg2 = new RegExp(",<tspan baseline-shift=\"super\" style=\"font-size:0.5rem\">[0-9]+</tspan>", 'g');
  let text1 = text.replace(reg1, "<tspan baseline-shift=\"super\" style=\"font-size:0.5rem\">$&</tspan>");
  let text2 = text1.replace(reg2, f)
  let text3 = text2.replaceAll("Y", "Ψ")
  let text4 = text3.replaceAll("tau", "τ")
  return text4
  // modification2SupOrSub("m2G")
  // 'm<sup>2</sup>G'
  // modification2SupOrSub("m2,2tau")
  // 'm<sup>2</sup><sub>2</sub>τ'
}
</script>

<style scoped>
/* 深度选择器适配 D3 生成的 DOM */
:deep(.link-path) {
  transition: stroke-width 0.2s, opacity 0.2s;
  /* 移除硬编码颜色，让线段默认继承 HSL 变量 */
}

:deep(.is-active) {
  stroke: hsl(var(--accent)) !important;
  stroke-width: 4px !important;
  opacity: 1 !important;
}

/* 弦图旋转动画微调 */
:deep(.outer-node-group) {
  cursor: pointer;
  transition: transform 0.3s ease;
}
</style>

