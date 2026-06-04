
import strawberry
from typing import List, Any, Annotated, Union
from .base import BaseResponse, ErrorMessage # 👈 相对路径引入



@strawberry.type
class PositionAnalysisType:
    position_id: str = ""
    # Dataset A 的统计数据
    resA_A: float = 0.0
    resA_C: float = 0.0
    resA_G: float = 0.0
    resA_T: float = 0.0
    resA_total: float = 0.0
    
    # Dataset B 的统计数据
    resB_A: float = 0.0
    resB_C: float = 0.0
    resB_G: float = 0.0
    resB_T: float = 0.0
    resB_total: float = 0.0

    @classmethod
    def from_dict(cls, data: dict) -> "PositionAnalysisType":
        """
        由于分析结果是 Service 计算出的字典列表，
        这里使用 from_dict 风格进行转换
        """
        def get_f(key: str, default: float = 0.0):
            val = data.get(key)
            return float(val) if val is not None else default

        return cls(
            position_id=str(data.get("position_id", "")),
            resA_A=get_f("resA_A"),
            resA_C=get_f("resA_C"),
            resA_G=get_f("resA_G"),
            resA_T=get_f("resA_T"),
            resA_total=get_f("resA_total"),
            resB_A=get_f("resB_A"),
            resB_C=get_f("resB_C"),
            resB_G=get_f("resB_G"),
            resB_T=get_f("resB_T"),
            resB_total=get_f("resB_total"),
        )


@strawberry.type
class PositionAnalysisList(BaseResponse):
    items: List[PositionAnalysisType]
    total_count: int

# 这里的 ErrorMessage 假设你已经在其他地方定义好了
PositionAnalysisResponse = Annotated[
    Union[PositionAnalysisList, ErrorMessage],
    strawberry.union("PositionAnalysisResponse")
]