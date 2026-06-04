
import strawberry
from strawberry.schema.config import StrawberryConfig
from .extensions import TraceIDExtension
from .resolvers import Query


schema = strawberry.Schema(
    query=Query,
    extensions=[TraceIDExtension], # 👈 挂载后全站生效
    config=StrawberryConfig(auto_camel_case=False) # 👈 关键点：禁用自动转驼峰
)


# 这是一个非常关键的问题！你完全不用担心“大面积改源码”，在 2026 年的现代开发中，我们不需要向工具妥协，而是让工具服从我们的命名习惯。
# 之所以报错，是因为 Strawberry GraphQL 默认开启了“自动转驼峰” (Auto CamelCase)。它认为 Python 习惯用 snake_case，而 GraphQL 前端习惯用 camelCase。
# 🛠️ 终极解决方案：全局关闭自动转驼峰
# 你只需要在定义 Schema 的地方（通常是 app/graphql/schema.py），加上一行配置。这样，你的 GraphQL 字段名将永远和 Python 变量名保持 100% 一致。
# 请修改你的 app/graphql/schema.py：
# python
# from strawberry.schema.config import StrawberryConfig
# from .resolvers import Query

# # 在这里增加 config 参数
# schema = strawberry.Schema(
#     query=Query,
#     config=StrawberryConfig(auto_camel_case=False) # 👈 关键点：禁用自动转驼峰
# )
# 请谨慎使用此类代码。

# 💡 为什么我强烈建议你这么做？
# 前后端对齐：你的 REST 接口（Router）返回的是 total_count，如果 GraphQL 返回 totalCount，前端开发人员会非常痛苦，因为他们要为同一个字段写两套解析逻辑。
# 拒绝改源码：加上这行配置后，你所有的 total_count、raw_name、modified_sequence 都不需要改，GraphQL 会直接认下划线写法。
# 减少测试成本：你在 rest.test 里写的下划线语句将直接生效，不再需要手动改来改去。
# 🚀 部署时的影响
# 部署时完全不需要修改任何业务逻辑代码。由于配置是在 Schema 对象初始化时完成的，它会影响生成的内省（Introspection）文档。前端只需要统一按照下划线风格调用即可。
