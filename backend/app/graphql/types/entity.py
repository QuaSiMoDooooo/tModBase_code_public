

import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage
import json



# 💡 定义一个内部清洗函数，处理 MySQL 的单引号和字符串数组
def parse_mysql_array(val: Any) -> Any:
    if not val: return []
    if isinstance(val, (list, dict)): return val  # 已经是解析好的（如来自缓存）
    if isinstance(val, str) and val.startswith('['):
        try:
            # 兼容 MySQL 存入的单引号字符串 ['A', 'B'] -> ["A", "B"]
            return json.loads(val.replace("'", '"'))
        except:
            return []
    return val


@strawberry.type
class EntityType:
    id: int
    name: str = ""
    raw_name: str = ""
    dataset: str = ""
    modified_sequence: str = ""

    # 💡 核心对齐：将字段类型从 str 升级为实际的数值或数组类型
    # 这样前端拿到后直接就是对象，无需 safeParse
    cov: Optional[List[float]] = strawberry.field(default_factory=list)
    stop: Optional[List[float]] = strawberry.field(default_factory=list)
    mismatch: Optional[List[List[float]]] = strawberry.field(default_factory=list)
    per_mismatch: Optional[List[List[float]]] = strawberry.field(default_factory=list)

    seq: str = ""
    total: int = 0
    counts: int = 0
    per_counts: float = 0.0

    # 归一化后的数据也直接对齐
    cov_ng: Optional[List[float]] = strawberry.field(default_factory=list)
    stop_ng: Optional[List[float]] = strawberry.field(default_factory=list)
    mismatch_ng: Optional[List[List[float]]] = strawberry.field(default_factory=list)
    per_mismatch_ng: Optional[List[List[float]]] = strawberry.field(default_factory=list)


    @classmethod
    def from_model(cls, data: Any) -> "EntityType":
        """
        在后端转换层彻底完成「数据脱壳」。
        """
        def get_v(key: str, default: Any = None):
            # 兼容字典和对象取值
            val = data.get(key) if isinstance(data, dict) else getattr(data, key, None)
            return val if val is not None else default
        
        def safe_numeric_convert(val: Any, is_float: bool = False):
            """
            🚀 模仿老代碼的 parseFloat 邏輯：
            如果數據庫字段 (longtext) 裡塞了數組字符串或垃圾數據，靜默返回 0
            """
            if val is None or val == "": return 0.0 if is_float else 0
            try:
                # 如果是 "[0,0]" 這種數據，str(val).split(',')[0] 處理會更像 parseFloat
                # 但最安全的是直接攔截非數字開頭的內容
                str_val = str(val).strip()
                if str_val.startswith('[') or not str_val:
                    return 0.0 if is_float else 0
                
                f_val = float(str_val)
                return f_val if is_float else int(f_val)
            except (ValueError, TypeError):
                return 0.0 if is_float else 0

        return cls(
            id=get_v("id", 0),
            name=get_v("name", ""),
            raw_name=get_v("raw_name", ""),
            dataset=get_v("dataset", ""),
            modified_sequence=get_v("modified_sequence", ""),

            # 💡 这里会自动调用 parse_mysql_array 转为 Python List
            cov=parse_mysql_array(get_v("cov")),
            stop=parse_mysql_array(get_v("stop")),
            mismatch=parse_mysql_array(get_v("mismatch")),
            per_mismatch=parse_mysql_array(get_v("per_mismatch")),
            
            seq=get_v("seq", ""),
            # 💡 使用安全轉換，徹底解決 Pseudo_SCE 報錯
            total=int(safe_numeric_convert(get_v("total"))),
            counts=int(safe_numeric_convert(get_v("counts"))),
            per_counts=float(safe_numeric_convert(get_v("per_counts"), is_float=True)),
       
            
            cov_ng=parse_mysql_array(get_v("cov_ng")),
            stop_ng=parse_mysql_array(get_v("stop_ng")),
            mismatch_ng=parse_mysql_array(get_v("mismatch_ng")),
            per_mismatch_ng=parse_mysql_array(get_v("per_mismatch_ng"))
        )
    

# 统一错误返回形式
@strawberry.type
class EntityList(BaseResponse):
    items: List[EntityType]
    total_count: int # 增加总数统计
    trace_id: str = "N/A"
    # has_more: bool = False # 新增：标识是否还有后续数据


DatasetEntityResult = Annotated[
    Union[EntityList, ErrorMessage], 
    strawberry.union("DatasetEntityResult")
]
