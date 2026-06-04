from typing import List, Optional, Any
import strawberry
from strawberry.types import Info
from strawberry.types.nodes import SelectedField
from sqlalchemy.orm import load_only

def get_selected_fields(model: Any, info: Info, required_fields: Optional[List[str]] = None):
    # 1. 必需字段安全初始化
    req_fields = required_fields if isinstance(required_fields, list) else []
    field_names = []

    # 2. 深度拆解 Strawberry 的 info 结构
    # info.selected_fields 是一个 List[SelectedField]
    if info.selected_fields and isinstance(info.selected_fields, list) and len(info.selected_fields) > 0:
        # 拿到当前的 root 字段 (例如 dataset_entities)
        root_selection_field = info.selected_fields[0]
        
        # 核心修复点：selections 属性可能为 None，必须强制转为列表
        raw_selections = getattr(root_selection_field, "selections", [])
        actual_selections = raw_selections if raw_selections is not None else []
        
        # 3. 安全迭代
        for field in actual_selections:
            if isinstance(field, SelectedField):
                # 检查模型是否有该属性
                if hasattr(model, field.name):
                    field_names.append(field.name)

    # 4. 强制合并后端必需字段
    for req_f in req_fields:
        if req_f not in field_names and hasattr(model, req_f):
            field_names.append(req_f)

    # 5. 兜底：如果没有选出任何有效字段，返回 None 以免 load_only 报错
    if not field_names:
        return None

    # 6. 生成 SQLAlchemy 加载选项
    return load_only(*(getattr(model, name) for name in field_names))


def get_selected_columns(info: strawberry.Info) -> List[str]:
    """通用工具：提取前端勾選的字段名"""
    if not info.selected_fields:
        return []
    
    # 邏輯優化：處理可能的嵌套（如 all_dataset_entries -> items）
    root_selection = info.selected_fields[0]
    selections = getattr(root_selection, "selections", [])
    
    # 如果有 items 嵌套（常見於你的 List 結構），則深挖一層
    for s in selections:
        if getattr(s, "name", "") == "items":
            selections = getattr(s, "selections", [])
            break
            
    return [f.name for f in selections if hasattr(f, "name")]