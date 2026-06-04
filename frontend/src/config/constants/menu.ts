// src/config/constants/menu.ts
import type { MenuItem } from "../schemas/menu";

export const menuConfig: MenuItem[] = [
  { 
    id: "h1", 
    name: "Home", 
    path: "/home", 
    icon: "Home" 
  },
  { 
    id: "d1", 
    name: "Dataset", 
    path: "/dataset", 
    icon: "Database",
    children: [
      { id: "d1-1", name: "Sub-Item", path: "/dataset/sub" }
    ]
  },
    //  其他  
];