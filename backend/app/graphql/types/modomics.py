
import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage


# Modomics 模型是通过代码动态注入了 100 多个字段（-1, 1-76, e系列等），而在 GraphQL 中字段必须显式声明，且不能以数字开头。
# 为了解决这个问题，我们需要：
# 统一加前缀：给所有动态字段名加 pos_ 前缀（例如 1 变成 pos_1），以符合 GraphQL 规范。


@strawberry.type
class ModomicsType:
    id: int 
    name: str = ""
    species: str = ""
    modified_sequence: str = ""

    # --- 动态字段声明 (必须显式列出，否则 GraphQL 无法查询) ---
    # 数字列加 pos_ 前缀，e系列
    pos_neg_1: Optional[str] = "" # 对应 -1
    # pos_1 到 pos_76
    # 示例
    pos_1: Optional[str] = ""
    pos_2: Optional[str] = ""
    pos_3: Optional[str] = ""
    pos_4: Optional[str] = ""
    pos_5: Optional[str] = ""
    pos_6: Optional[str] = ""
    pos_7: Optional[str] = ""
    pos_8: Optional[str] = ""
    pos_9: Optional[str] = ""
    pos_10: Optional[str] = ""
    pos_11: Optional[str] = ""
    pos_12: Optional[str] = ""
    pos_13: Optional[str] = ""
    pos_14: Optional[str] = ""
    pos_15: Optional[str] = ""
    pos_16: Optional[str] = ""
    pos_17: Optional[str] = ""
    pos_18: Optional[str] = ""
    pos_19: Optional[str] = ""
    pos_20: Optional[str] = ""
    pos_21: Optional[str] = ""
    pos_22: Optional[str] = ""
    pos_23: Optional[str] = ""
    pos_24: Optional[str] = ""
    pos_25: Optional[str] = ""
    pos_26: Optional[str] = ""
    pos_27: Optional[str] = ""
    pos_28: Optional[str] = ""
    pos_29: Optional[str] = ""
    pos_30: Optional[str] = ""
    pos_31: Optional[str] = ""
    pos_32: Optional[str] = ""
    pos_33: Optional[str] = ""
    pos_34: Optional[str] = ""
    pos_35: Optional[str] = ""
    pos_36: Optional[str] = ""
    pos_37: Optional[str] = ""
    pos_38: Optional[str] = ""
    pos_39: Optional[str] = ""
    pos_40: Optional[str] = ""
    pos_41: Optional[str] = ""
    pos_42: Optional[str] = ""
    pos_43: Optional[str] = ""
    pos_44: Optional[str] = ""
    pos_45: Optional[str] = ""
    pos_46: Optional[str] = ""
    pos_47: Optional[str] = ""
    pos_48: Optional[str] = ""
    pos_49: Optional[str] = ""
    pos_50: Optional[str] = ""
    pos_51: Optional[str] = ""
    pos_52: Optional[str] = ""
    pos_53: Optional[str] = ""
    pos_54: Optional[str] = ""
    pos_55: Optional[str] = ""
    pos_56: Optional[str] = ""
    pos_57: Optional[str] = ""
    pos_58: Optional[str] = ""
    pos_59: Optional[str] = ""
    pos_60: Optional[str] = ""
    pos_61: Optional[str] = ""
    pos_62: Optional[str] = ""
    pos_63: Optional[str] = ""
    pos_64: Optional[str] = ""
    pos_65: Optional[str] = ""
    pos_66: Optional[str] = ""
    pos_67: Optional[str] = ""
    pos_68: Optional[str] = ""
    pos_69: Optional[str] = ""
    pos_70: Optional[str] = ""
    pos_71: Optional[str] = ""
    pos_72: Optional[str] = ""
    pos_73: Optional[str] = ""
    pos_74: Optional[str] = ""
    pos_75: Optional[str] = ""
    pos_76: Optional[str] = ""
    #
    pos_17a: Optional[str] = ""
    pos_20a: Optional[str] = ""
    pos_20b: Optional[str] = ""
    #
    e1: Optional[str] = ""
    e2: Optional[str] = ""
    e3: Optional[str] = ""
    e4: Optional[str] = ""
    e5:Optional[str] = ""
    #
    e11: Optional[str] = ""
    e12: Optional[str] = ""
    e13: Optional[str] = ""
    e14: Optional[str] = ""
    e15: Optional[str] = ""
    e16: Optional[str] = ""
    e17: Optional[str] = ""
    #
    e21: Optional[str] = ""
    e22: Optional[str] = ""
    e23: Optional[str] = ""
    e24: Optional[str] = ""
    e25: Optional[str] = ""
    e26: Optional[str] = ""
    e27: Optional[str] = ""

    @classmethod
    def from_model(cls, data: Any) -> "ModomicsType":
        """自动映射数据库动态字段到 GraphQL 类型"""
        def get_v(key: str, default: str = ""):
            val = data.get(key) if isinstance(data, dict) else getattr(data, key, None)
            return str(val) if val is not None else default

        # 1. 映射固定字段
        instance = cls(
            id=int(get_v("id", "0")),
            name=get_v("name"),
            species=get_v("species"),
            modified_sequence=get_v("modified_sequence")
        )

        # 2. 映射动态字段 (与 Modomics Model 中的 all_dynamic_columns 对齐)
        # 这里的逻辑必须与你 Model 里的字段生成逻辑一致
        from app.models.modomics import all_dynamic_columns
        for col in all_dynamic_columns:
            # 转换字段名：数字或带负号的加 pos_ 前缀
            if col == "-1":
                gql_field = "pos_neg_1"
            else:
                gql_field = f"pos_{col}" if (col.isdigit() or col.startswith("-")) else col
            # 过滤特殊字符（如 17a -> pos_17a）
            if col in ["17a", "20a", "20b"]: gql_field = f"pos_{col}"
            
            if hasattr(instance, gql_field):
                setattr(instance, gql_field, get_v(col))
        
        return instance


@strawberry.type
class ModomicsNameList(BaseResponse):
    items: List[ModomicsType]
    total_count: int 
    has_more: bool 


ModomicsNameResult = Annotated[
    Union[ModomicsNameList, ErrorMessage],
    strawberry.union("ModomicsNameResult")
]
