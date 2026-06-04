// 将“高亮计算”、“路由跳转”、“主题联动”抽离。这样无论导航栏长什么样（横向、纵向、悬浮窗），
// 逻辑都是通用的

// src/hooks/useNavigation.ts
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import type { MenuItem } from "@/config/menu";

export function useNavigation(menuItems: MenuItem[]) {
  const route = useRoute();
  const router = useRouter();

  // 抽象后的高亮逻辑：不再写死 view 后缀判断
  const activePath = computed(() => {
    const current = route.path;
    // 逻辑：寻找最匹配的菜单项（支持子页面自动回落到父级菜单）
    const match = menuItems.find(item => current.startsWith(item.path));
    return match ? match.path : "/home";
  });

  const navigateTo = (path: string) => router.push(path);

  return { activePath, navigateTo };
}
