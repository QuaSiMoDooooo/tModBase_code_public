<template>
  <svg 
    id="tModBase_Logo" 
    xmlns="http://w3.org" 
    viewBox="0 0 105.43 77.82"
    class="h-10 w-auto transition-all duration-300"
  >
    <!-- 定义剪切路径 -->
    <defs>
      <clipPath id="logo-clip" transform="translate(-4.31 -9.06)">
        <rect fill="none" x="11.2" y="19.71" width="40.5" height="71.23" />
      </clipPath>
    </defs>
    
    <!-- 第一组：跟随主色 (深蓝部分 -> Primary) -->
    <g clip-path="url(#logo-clip)" class="fill-primary transition-colors">
      <path d="M21.83,42H43.68V52.09H21.83Zm7.34,41.87q-2.73-3-2.73-8.84V29H38.22v43.1a4.17,4.17,0,0,0,.65,2.51,2.18,2.18,0,0,0,1.89.89h2.92V86.88H37.75Q31.9,86.88,29.17,83.89Z" transform="translate(-4.31 -9.06)" />
      <path d="M94.22,24.13h15.52V86.67H99V38.11l.43,2.75L87.51,79.7H77.1l-12-38,.43-3.61V86.67H54.86V24.13H70.39L82.3,66.28Z" transform="translate(-4.31 -9.06)" />
    </g>
    
    <!-- 独立的几何形状：跟随主色 (Primary) -->
    <circle class="fill-primary" cx="10.12" cy="37.43" r="10.12" />
    <polygon class="fill-primary" points="59.86 60.76 71.92 60.76 90.9 0.01 78.76 0.01 59.86 60.76" />
    <rect class="fill-primary" x="79.41" y="0.01" width="11.97" height="60.74" />
    
    <!-- 第二组：跟随辅助色 (橙色部分 -> Accent) -->
    <rect class="fill-accent transition-colors" x="38.88" y="0.02" width="11.97" height="60.74" />
    <polygon class="fill-accent transition-colors" points="72.54 60.75 59.29 60.75 41.5 0 53.64 0 72.54 60.75" />
    
    <!-- 第三组：中心小点 (背景色 -> Background) -->
    <circle class="fill-background" cx="10.12" cy="37.43" r="2.3" />
  </svg>
</template>
