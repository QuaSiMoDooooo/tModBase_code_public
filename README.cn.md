# tModBase

tModBase 是一个面向 tRNA 修饰研究的 Web 数据库与分析平台。项目整合了人工整理的 tRNA 修饰数据集、参考 tRNA 注释、修饰酶、基于 MODOMICS 的修饰位点信息、疾病与变异关联、表达谱、tsRNA 相关记录以及文献证据。平台同时提供交互式数据库页面和基于数据库证据的 AI 助手，用于以自然语言探索 tRNA 修饰相关数据。

本仓库包含 tModBase Web 应用的源码，包括 Vue 前端、FastAPI 后端、GraphQL/REST API、数据库服务层、本地部署脚本以及 AI 助手实现。

## 功能特点

- tRNA 修饰研究数据集的浏览、筛选与元数据检索。
- tRNA 层面的覆盖度、错配、终止、修饰和表达信息展示。
- 修饰与修饰酶目录页面，支持关联文献和跨表证据查看。
- 基于 MODOMICS 的跨物种、跨 tRNA 类型修饰位点查询。
- 疾病、变异、tsRNA、LC-MS、RMP 和差异表达数据视图。
- 热图、图表、表格以及面向序列和结构的可视化组件。
- 面向程序化访问的 REST 与 GraphQL API。
- 基于数据库证据的 AI 助手，结合结构化 MySQL 检索、文档/RAG 证据、PubMed 工具、序列搜索和大语言模型回答生成。

## 仓库结构

```text
tModBase/
├── backend/          # FastAPI 后端、GraphQL/REST API、ORM 模型、服务层、AI 助手
├── frontend/         # Vue 3 + Vite 前端应用
├── scripts/          # 本地服务、数据库、Ollama、RAG 和 BLAST 辅助脚本
├── README.md         # 英文项目概览
├── README.cn.md      # 中文项目概览
└── .gitignore        # 运行数据、数据库 dump、模型、日志和构建产物忽略规则
```

大型运行时文件不会纳入 Git。数据库 dump、本地 MySQL 数据、conda 环境、日志、Ollama 模型文件、生成的 RAG 索引和 BLAST 索引应根据具体部署环境在本地准备。

## 后端

后端位于 `backend/`，主要基于 FastAPI、Strawberry GraphQL、SQLAlchemy async ORM、Redis 和 MySQL 实现。

关键路径如下：

- `backend/app/main.py`
  FastAPI 应用入口。该文件挂载 `/api/v1` 下的 REST API、`/graphql` 下的 GraphQL 端点、`/chat/api` 下的 AI 助手端点，并在应用生命周期内初始化 Redis。

- `backend/app/api/`
  REST 路由目录，覆盖数据集、tRNA 条目、修饰、酶、文献、热图、疾病、变异、tsRNA 记录、表达数据、上传和流程相关接口。

- `backend/app/api/v1/api.py`
  聚合 REST 路由，并统一暴露在 `/api/v1` 前缀下。

- `backend/app/graphql/`
  GraphQL schema、上下文、dataloader、resolver 和响应类型。多数数据库页面通过这一层执行 GraphQL 查询。

- `backend/app/models/`
  SQLAlchemy ORM 模型目录，对应 tModBase 数据库表，包括数据集、tRNA 实体、修饰条目、酶、MODOMICS 记录、文献、参考 tRNA、疾病记录、变异、表达谱、RMP 和 tsRNA 表。

- `backend/app/services/`
  领域服务层，包含 REST 和 GraphQL 共同使用的查询、分页、缓存、数据转换、热图、表达数据和跨表组装逻辑。

- `backend/app/agent/`
  基于数据库证据的 AI 助手后端。该模块负责会话管理、模型配置、检索规划、MySQL 证据抽取、RAG 查询、PubMed 访问、基于 BLAST 的序列搜索以及最终回答生成。

- `backend/app/core/`
  数据库连接、Redis、常量、错误处理和统一 REST 响应等共享基础设施。

- `backend/app/loaders/`
  GraphQL dataloader，用于批量处理重复的嵌套查询。

- `backend/www/`
  后端分析和可视化流程使用的参考资源。

## 前端

前端位于 `frontend/`，主要基于 Vue 3、Vite、TypeScript、Pinia、Vue Router、Element Plus、ECharts、VXE Table 和 RNA 可视化工具实现。

关键路径如下：

- `frontend/src/main.ts`
  Vue 应用入口。

- `frontend/src/App.vue`
  根组件。

- `frontend/src/router/index.ts`
  前端路由定义，覆盖首页、数据集、tRNA、修饰、酶、比较、疾病、变异、tsRNA、动态数据、下载、教程、关于页面和 AI 助手页面。

- `frontend/src/views/`
  页面级 Vue 组件目录，主要模块包括数据集浏览、数据集详情、tRNA 视图、修饰视图、酶视图、动态数据、比较、下载、教程和 AI 助手界面。

- `frontend/src/views/ai-agent/AIAgent.vue`
  AI 助手聊天界面，支持模型选择、深度检索控制、流式响应处理、证据展示和本地会话状态。

- `frontend/src/components/`
  共享组件和领域组件，包括导航、通用表格、热图、饼图、tRNA 结构视图、序列单元格和图表组件。

- `frontend/src/services/`
  前端 REST 与 GraphQL API 客户端。

- `frontend/src/stores/`
  Pinia store，用于维护页面状态、表格数据、筛选条件、分页、图表和下载状态。

- `frontend/src/fornac/`
  RNA 二级结构可视化代码。

- `frontend/src/assets/`
  静态图片和教程资源。

## 数据库

tModBase 使用 MySQL 作为主数据库。由于数据库 dump 文件较大且与部署环境相关，本仓库不跟踪数据库 dump。本地部署时应将 dump 文件放置在 `database/` 目录后再执行初始化。

主要表组包括：

- 数据集元数据：`dataset_entry`
- tRNA 实体和数据集级信号：`entity`
- 修饰目录：`modification_entry`
- 修饰酶：`enzyme`、`modification_enzyme`
- MODOMICS 记录：`modomics`
- 文献：`publication`、`dataset_publication`、`enzyme_publication`
- 参考 tRNA：`hg38`、`mm39`、`sce`
- 位点级记录：`position`
- 疾病和变异记录：`disease`、`snp`
- tsRNA 记录：`ts`、`ts_modification`
- LC-MS、RMP 和表达数据：`lcms`、`rmp`、`rmp_de`、`trna_expression`、`trna_de`

## AI 助手

AI 助手是 tModBase 应用的一部分，目标是在回答自然语言问题时优先使用数据库证据，而不是仅依赖大语言模型自由生成。

AI 助手可使用以下能力：

- 面向 tModBase 数据表的结构化 MySQL 检索。
- 表结构和行级证据摘要。
- 文档和语义 RAG 索引。
- PubMed 搜索和基于 PMID 的摘要获取。
- 基于 BLAST 的序列检索。
- 基于大语言模型的工具规划、回答生成和回答审查。

AI 助手后端实现位于 `backend/app/agent/`，前端聊天页面位于 `frontend/src/views/ai-agent/AIAgent.vue`。

## 脚本

`scripts/` 目录包含本地安装和服务管理辅助脚本：

- `env.sh`
  定义项目本地环境变量。

- `init_database.sh`
  创建 MySQL 数据库和用户，并导入本地数据库 dump。

- `start_mysql.sh` / `stop_mysql.sh`
  启动和停止本地 MySQL 服务。

- `start_redis.sh` / `stop_redis.sh`
  启动和停止本地 Redis 服务。

- `start_backend.sh`
  启动 FastAPI 后端。

- `start_frontend.sh`
  启动 Vite 前端开发服务器。

- `start_ollama.sh` / `stop_ollama.sh`
  启动和停止 AI 与 embedding 工作流使用的本地 Ollama 服务。

- `rebuild_rag_embeddings.sh`
  重建语义 RAG embedding 索引。

- `build_blast_db.py`
  从 tModBase 序列数据构建 BLAST 数据库。

- `stop_all.sh`
  停止由项目脚本管理的本地服务。

## 本地开发

项目建议使用项目专用的 conda 环境运行。典型本地流程如下：

```bash
cd tModBase_code_public
source scripts/env.sh
scripts/start_mysql.sh
scripts/init_database.sh
scripts/start_redis.sh
scripts/start_backend.sh
scripts/start_frontend.sh
```

默认服务端口如下：

- 前端：`http://127.0.0.1:5173`
- 后端：`http://127.0.0.1:8000`
- GraphQL：`http://127.0.0.1:8000/graphql`
- MySQL：`127.0.0.1:3307`
- Redis：`127.0.0.1:6380`
- Ollama：`127.0.0.1:11434`

数据库 dump、模型文件、生成索引、运行时服务数据和日志不属于本仓库内容，应单独准备。

## API 概览

后端同时提供 REST 和 GraphQL API。

REST：

```text
/api/v1/*
```

GraphQL：

```text
/graphql
```

AI 助手：

```text
/chat/api/*
```

前端通过 `frontend/src/services/` 中的服务模块与这些 API 通信。

## 版本控制说明

本仓库有意排除以下内容：

- conda 环境；
- MySQL 运行数据；
- Redis 运行数据；
- 数据库 dump 文件；
- 日志；
- 前端构建产物；
- `node_modules`；
- Ollama 模型；
- RAG 索引；
- BLAST 索引；
- 生成的结果文件。

这些文件与具体环境相关，或可以重新生成，不应提交到源码版本控制中。
