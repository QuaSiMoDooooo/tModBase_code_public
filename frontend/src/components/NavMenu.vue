<template>
  <div class="flex flex-col min-h-screen bg-background">
    <nav class="sticky top-0 z-50 w-full border-b border-border bg-background/95 backdrop-blur shrink-0">
      <div class="container mx-auto flex h-16 items-center px-4">
        
        <!-- Logo 部分 -->
        <div class="flex items-center mr-8 cursor-pointer" @click="handleNavigate('/home')">
          <!-- <img src="@/assets/logo.svg" class="h-10 w-10 transition-all duration-300 logo-theme-filter" alt="logo" /> -->
          <Logo />
          <span class="ml-2 font-bold text-xl text-primary hidden sm:inline-block">tModBase</span> 
          <span class="ml-1 font-bold text-accent text-sm mt-1">v2.0</span>
        </div>

        <!-- 宽屏导航 (lg: 1024px 以上显示) -->
        <div class="hidden lg:flex flex-1 items-center space-x-1 mr-4">
          <button
            v-for="item in menuList"
            :key="item.path"
            @click="handleNavigate(item.path)"
            class="px-3 py-2 text-base font-semibold rounded-md transition-colors hover:bg-accent hover:text-accent-foreground"
            :class="[activeMenuIndex === item.path ? 'text-primary bg-primary/10' : 'text-muted-foreground']"
          >
            {{ item.name }}
          </button>
        </div>
        <!-- 右侧工具栏：主题切换 -->
        <div class="flex items-center space-x-3 ml-auto">
          <!-- 主题切换器 -->
          <div class="relative group/theme">
            <!-- <button class="p-2 hover:bg-muted rounded-full transition-colors flex items-center">
              <Palette class="w-5 h-5 text-muted-foreground" />
            </button> -->
            
            <!-- 下拉颜色选择 -->
            <!-- NavMenu.vue 主题切换部分 - 正式版 -->
            <DropdownMenu v-model:open="isThemeMenuOpen">
              <DropdownMenuTrigger class="p-2 hover:bg-muted rounded-full transition-colors">
                <Palette class="w-5 h-5 text-muted-foreground" />
              </DropdownMenuTrigger>
              
              <DropdownMenuContent align="end" class="w-36 p-2 mt-2">
                <div class="text-[10px] text-muted-foreground mb-2 px-1 uppercase font-bold">change theme</div>
                <div class="grid grid-cols-3 gap-2">
                  <button 
                    v-for="t in themes" 
                    :key="t.id"
                    @click="setTheme(t.id)"
                    class="w-8 h-8 rounded-full border-2 transition-all hover:scale-110"
                    :class="[t.color, currentTheme === t.id ? 'border-foreground' : 'border-transparent']"
                  />
                </div>
              </DropdownMenuContent>
            </DropdownMenu>

            <!-- <div class="absolute right-0 top-full mt-1 w-32 bg-popover border border-border shadow-xl rounded-lg hidden group-hover/theme:block p-2 z-[60]">
              <div class="text-[10px] text-muted-foreground mb-2 px-1 uppercase font-bold tracking-wider">切换主题</div>
              <div class="grid grid-cols-3 gap-2">
                <button 
                  v-for="t in themes" 
                  :key="t.id"
                  @click="setTheme(t.id)"
                  class="w-7 h-7 rounded-full border-2 transition-all hover:scale-110"
                  :class="[t.color, currentTheme === t.id ? 'border-foreground scale-110' : 'border-transparent']"
                  :title="t.name"
                ></button>
              </div>
            </div> -->
          </div>

          <!-- 窄屏菜单 -->
          <!-- 窄屏菜单：现在使用正式的 Dropdown 组件 -->
          <div class="lg:hidden">
            <DropdownMenu>
              <DropdownMenuTrigger class="p-2 border rounded-md hover:bg-accent hover:text-accent-foreground transition-all">
                <Menu class="w-5 h-5" />
              </DropdownMenuTrigger>
              
              <DropdownMenuContent align="end" class="w-56 mt-2">
                <DropdownMenuItem 
                  v-for="item in menuList" 
                  :key="item.path"
                  @click="handleNavigate(item.path)"
                  class="cursor-pointer"
                  :class="{ 'bg-primary/10 text-primary font-semibold': activeMenuIndex === item.path }"
                >
                  {{ item.name }}
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </div>
    </nav>

    <!-- 内容包裹层 (取代 el-row/el-col) -->
    <main class="flex-1 container mx-auto px-4 py-6">
      <!-- 低代码逻辑：根据 meta 判断是否包裹 Card -->
      <div v-if="route.meta.useCard !== false" class="rounded-xl border bg-card text-card-foreground shadow-sm p-6">
        <router-view />
      </div>
      <router-view v-else />
    </main>

    <!-- 3. 页脚：它现在会老老实实呆在最下面 -->
    <footer class="shrink-0 border-t border-border py-8 text-center text-sm text-muted-foreground bg-muted/30">
      <div class="container mx-auto">
        <p>© 2020-2026 Qu Lab. School of Life Science, Sun Yat-sen University, China.</p>
        <p @click="toRescue" class="mt-2 cursor-pointer hover:underline text-primary/80">
          粤ICP备2022117507号
        </p>
      </div>
    </footer>
  </div>
</template>

<script setup lang="ts">
import Logo from '@/components/common/Logo.vue'
import { computed, ref, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { Menu, LayoutDashboard, Palette} from "lucide-vue-next"; // 引入图标
import { 
  DropdownMenu, 
  DropdownMenuTrigger, 
  DropdownMenuContent, 
  DropdownMenuItem 
} from '@/components/ui/dropdown-menu' // 假设你已安装 shadcn dropdown

const route = useRoute();
const router = useRouter();

// --- 1. 主题切换逻辑 ---
const themes = [
  { name: '默认(生物绿)', id: 'default', color: 'bg-[#a0d911]' },
  { name: '海洋蓝', id: 'ocean', color: 'bg-[#0ea5e9]' },
  { name: '日落橙', id: 'sunset', color: 'bg-[#f97316]' },
];

const currentTheme = ref(localStorage.getItem('theme') || 'default');

// 增加一个变量来手动控制主题下拉框的开关
const isThemeMenuOpen = ref(false);
const setTheme = (themeId: string) => {
  currentTheme.value = themeId;
  const html = document.documentElement;
  if (themeId === 'default') {
    html.removeAttribute('data-theme');
  } else {
    html.setAttribute('data-theme', themeId);
  }
  localStorage.setItem('theme', themeId);

  // --- 关键修复：选择后关闭菜单 ---
  isThemeMenuOpen.value = false;
};

// 初始化加载主题
onMounted(() => setTheme(currentTheme.value));

// 1. 定义菜单配置 (未来可移至 src/config/menu.ts)
interface MenuItem {
  name: string;
  path: string;
}

const menuList: MenuItem[] = [
  { name: "Home", path: "/home" },
  { name: "Dataset", path: "/dataset" },
  { name: "Dynamics", path: "/dynamics" },
  { name: "Mod2Compare", path: "/mod2compare" },
  { name: "tRNA", path: "/trna" },
  { name: "Position", path: "/position" },
  { name: "Modification", path: "/modification" },
  { name: "Enzyme", path: "/enzyme" },
  { name: "Mod2tsRNA", path: "/mod-to-tsrna" },
  { name: "Mod2Disease", path: "/mod-to-disease" },
  { name: "Mod2Var", path: "/mod-to-var" },
  { name: "Tutorial", path: "/tutorial" },
  { name: "AI Assistant", path: "/ai-agent" },
  { name: "Download", path: "/download" },
  { name: "About", path: "/about" },
];

// 2. 核心逻辑：高亮索引计算 (适配 -view 后缀)
const activeMenuIndex = computed(() => {
  const path = route.path;
  if (path.toLowerCase().includes('/trna-view')) return "/dataset";
  const baseHeaderOfPath = path.split('-view')[0];
  const exists = menuList.some(item => item.path === baseHeaderOfPath);
  return exists ? baseHeaderOfPath : "/home";
});

const handleNavigate = (path: string) => {
  router.push(path);
};

const toRescue = () => {
  window.open("https://miit.gov.cn", "_blank");
};



</script>


<style scoped>
/* 隐藏滚动条但保留功能 */
.no-scrollbar::-webkit-scrollbar {
  display: none;
}
.no-scrollbar {
  -ms-overflow-style: none;
  scrollbar-width: none;
}

</style>
