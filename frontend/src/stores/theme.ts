import { defineStore } from "pinia";
import { ref, watch } from 'vue'

export const useThemeStore = defineStore('theme', () => {
    // 默认主题为空（即 style.css 里的 :root 生效）
    const currentTheme = ref(localStorage.getItem('theme') || 'default')

    const updateFavicon = (themeId: string) => {
    const ids = ['default', 'ocean', 'sunset'];
    ids.forEach(id => {
        const el = document.getElementById(`favicon-${id}`) as HTMLLinkElement;
        if (el) {
        // 只有匹配当前主题的才生效，其他全部禁用
        el.disabled = (id !== themeId);
        // 兼容某些老浏览器不认识 disabled 属性，手动删减 rel
        el.rel = (id === themeId) ? 'icon' : 'alternate icon';
        }
    });
    }



    // 核心逻辑：监听变化并修改 DOM 属性
    watch(currentTheme, (val) => {
        const html = document.documentElement
        if ( val === 'default') {
            html.removeAttribute('data-theme')
        } else {
            html.setAttribute('data-theme', val)
        }

        updateFavicon(val) // 同步更新Favicon
        localStorage.setItem('theme', val)
    }, {immediate: true})

    const setTheme = (theme: string) => {
        currentTheme.value = theme
    }
    return { currentTheme, setTheme}
})