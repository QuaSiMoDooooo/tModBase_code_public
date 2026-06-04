import strawberry

@strawberry.type
class BaseResponse:
    # 统一加上 trace_id，这样前端无论调哪个 Query 都能拿到
    trace_id: str = "N/A"


@strawberry.type 
class ErrorMessage:
    message: str 
    code: str = "INTERNAL_ERROR"


# --- 新增：分页输入参数 ---
@strawberry.input
class PaginationInput:
    limit: int = 100
    offset: int = 0