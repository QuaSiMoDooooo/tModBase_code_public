<template>
  <div class="w-full border rounded-xl overflow-hidden bg-card shadow-sm h-[650px] flex flex-col">
    <vxe-table
      class="flex-1 vxe-table--bio"
      :data="data"
      height="auto"
      auto-resize
      sync-resize
      border="inner"
      :loading="loading"
      :row-config="{ isHover: true, isCurrent: true }"
      @cell-click="(e) => emit('cell-click', e)"
    >
      <vxe-column v-for="col in columns" :key="col.field" v-bind="getVxeColumnProps(col)">
        <!-- 1:1 还原自定义表头 -->
         <!-- CommonTable.vue 内部：修复表头对齐与排序图标 -->
      <template #header="{ column }">
        <div class="flex flex-col gap-2 w-full mt-2">
          
          <!-- 第一行：标题 + 排序图标 (左右对齐) -->
          <div class="flex items-center justify-between w-full h-5">
            <!-- 标题字体加大：text-[15px] 500字重 -->
            <span class="text-[14px] font-semibold text-primary truncate mr-2 leading-none">
              {{ col.title }}
            </span>
            
            <!-- 排序箭头组 -->
            <div 
              class="flex flex-col -space-y-3.5 cursor-pointer shrink-0 ml-auto transition-opacity hover:opacity-100 opacity-20 mt-1" 
              @click.stop="emit('sort', col)"
            >
              <!-- 上箭头：当状态为 asc 时高亮 -->
              <ChevronUp 
                :class="col.order === 'asc' ? 'text-primary' : 'text-muted-foreground/30'" 
              />
              <!-- 下箭头：当状态为 desc 时高亮 -->
              <ChevronDown 
                :class="col.order === 'desc' ? 'text-primary' : 'text-muted-foreground/30'" 
              />
            </div>
          </div>

          <!-- 第二行：统一高度与长度的过滤框 -->
          <div class="relative w-full">
            <Search class="absolute left-2 top-1/2 -translate-y-1/2 w-2.5 h-2.5 text-muted-foreground/60" />
            <input 
              v-model="searchForms[col.field]"
              placeholder="Filter..."
              class="w-full h-7 pl-7 pr-1 text-[11px] bg-muted/40 border border-border/50 rounded-md focus:bg-background focus:ring-1 focus:ring-primary/30 focus:border-primary outline-none transition-all"
              @input="emit('search')"
            />
          </div>
        </div>
      </template>

        <!-- <template #header="{ column }">
          <div class="flex flex-col gap-2 w-full py-1">
            <div class="flex items-center justify-between w-full group/head">
              <span class="text-[14px] font-bold text-primary/90 truncate mr-1">{{ col.title }}</span>
              <div 
                class="flex flex-col -space-y-1.5 cursor-pointer transition-colors group-hover:opacity-100 shrink-0 ml-auto"
                @click.stop="emit('sort', column)"  
              >
                <ChevronUp :class="" />
                <ChevronDown :class="" />
              </div>
            </div>
            <div class="relative w-full">
              <Search class="absolute left-2 top1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground/60" />
              <input 
                v-model="searchForms[col.field]"
                placeholder="Filter..."
                class="w-full h-8 pl-8 pr-2 text-[12px] bg-muted/40 border border-border/50 rounded-md focus:bg-background focus:ring-1 focus:ring-primary/30 focus:border-primary outline-none transition-all"
                @input="emit('search')"
              />
              <div class="flex flex-col -space-y-1 cursor-pointer opacity-30 group-hover:opacity-100 transition-opacity" @click.stop="emit('sort', column)">
                <ChevronUp class="w-3 h-3" />
                <ChevronDown class="w-3 h-3" />
              </div>
            </div>
          </div>
        </template> -->

        <!-- 1:1 还原动态单元格渲染 -->
        <template #default="{ row }">
          <!-- 场景 1: Treatment (标签组) -->
          <div v-if="col.renderType === 'tag'" class="flex flex-wrap gap-1.5 py-2">
            <Badge v-for="item in splitSemicolon(row[col.field])" :key="item" :variant="getBadgeVariant(item)" class="text-[10px] px-2">
              {{ item }}
            </Badge>
          </div>

          <!-- 场景 2: List (Sample/SRR 纯换行) -->
          <div v-else-if="col.renderType === 'list'" class="flex flex-col gap-1 py-2 text-xs text-muted-foreground leading-relaxed">
            <span v-for="item in splitSemicolon(row[col.field])" :key="item">{{ item }}</span>
          </div>

          <!-- 场景 3: 重要列 (Dataset 链接) -->
          <span v-else-if="col.renderType === 'important'" class="text-primary font-bold hover:underline cursor-pointer">
            {{ row[col.field] }}
          </span>

          <!-- 场景 4: 默认文本 -->
          <span v-else class="text-sm whitespace-pre-wrap py-2 block">{{ row[col.field] }}</span>
        </template>
      </vxe-column>
    </vxe-table>
  </div>
</template>

<script setup lang="ts">
import { Search, ChevronUp, ChevronDown } from 'lucide-vue-next';
import { Badge } from '@/components/ui/badge';
import type { TableColumn } from '@/config/schemas/table';

const props = defineProps<{
  columns: TableColumn[];
  data: any[];
  searchForms: Record<string, string>;
  loading?: boolean;
}>();

// 核心技巧：编写一个函数过滤掉 vxe 不认识的自定义属性
const getVxeColumnProps = (col: TableColumn) => {
  const { renderType, ...vxeProps } = col; // 提取出 renderType，剩下的才是 vxe 的原生 props
  return vxeProps;
};

const emit = defineEmits(['cell-click', 'search', 'sort']);

// 工具函数：处理分号换行
const splitSemicolon = (val: any) => {
  if (!val) return [];
  return String(val).split(/[;；]/).map(s => s.trim()).filter(Boolean);
};

// 工具函数：处理 Treatment 标签变体
const getBadgeVariant = (item: string) => {
  const text = item.toLowerCase().trim();
  if (text === 'untreated') return 'info';
  if (text.includes('dm treated')) return 'destructive';
  return 'default'; // 默认生物绿
};
</script>



<style scoped>
/* 样式已整合进全局 vxe-table.css，此处保持干净 */
/* 确保标题和图标在同一行，且左右撑开 */
.flex.items-center.justify-between {
  min-height: 24px; /* 保证即使标题文字较短，这一行的高度也是固定的 */
}

/* 调整标题文字大小，解决你图片中提到的“比内容大一些” */
.text-\[14px\] {
  font-size: 14px;
  letter-spacing: 0.02em; /* 增加一点字间距，更具科研质感 */
}
</style>
