# app/graphql/extensions.py (新建)

from strawberry.extensions import SchemaExtension

class TraceIDExtension(SchemaExtension):
    def on_operation(self):
        # 1. 从 context 获取我们在 Middleware 存入的 request
        request = self.execution_context.context.get("request")
        trace_id = getattr(request.state, "trace_id", "N/A") if request else "SVR_GQL_UNKNOWN"
        
        yield # 执行 Resolver 逻辑
        
        # 2. 逻辑执行完后，检查结果对象，如果有 trace_id 字段就自动填入
        result = self.execution_context.result
        if result and result.data:
            # 遍历 data 里的顶级节点（如 all_dataset_entries）
            for key in result.data:
                node = result.data[key]
                if isinstance(node, dict) and "trace_id" in node:
                    node["trace_id"] = trace_id
