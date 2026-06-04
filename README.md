# tModBase

tModBase is a web-accessible database and analysis platform for tRNA modification studies. The project integrates curated tRNA modification datasets, reference tRNA annotations, modification enzymes, MODOMICS-derived site information, disease and variant associations, expression profiles, tsRNA-related records, and publication evidence. It provides both interactive database pages and a database-grounded AI assistant for natural-language exploration of tRNA modification data.

This repository contains the source code for the tModBase web application, including the Vue front end, FastAPI back end, GraphQL/REST APIs, database service layer, local deployment scripts, and AI assistant implementation.

## Features

- Dataset browsing and metadata search for tRNA modification studies.
- tRNA-level views with coverage, mismatch, stop, modification, and expression information.
- Modification and enzyme catalog pages with related publications and cross-table evidence.
- MODOMICS-based modification-site lookup across species and tRNA types.
- Disease, variant, tsRNA, LC-MS, RMP, and differential-expression data views.
- Heatmap, chart, table, and sequence/structure-oriented visualizations.
- REST and GraphQL APIs for programmatic access.
- Database-grounded AI assistant that combines structured MySQL retrieval, document/RAG evidence, PubMed tools, sequence search, and LLM-based response synthesis.

## Repository Layout

```text
tModBase/
├── backend/          # FastAPI backend, GraphQL/REST APIs, ORM models, services, AI assistant
├── frontend/         # Vue 3 + Vite frontend application
├── scripts/          # Local service, database, Ollama, RAG, and BLAST helper scripts
├── README.md         # Project overview
└── .gitignore        # Runtime, database dump, model, log, and build-output ignore rules
```

Large runtime files are intentionally not included in Git. Database dumps, local MySQL data, conda environments, logs, Ollama model files, generated RAG indexes, and BLAST indexes should be prepared locally according to the deployment environment.

## Backend

The backend is located in `backend/` and is implemented with FastAPI, Strawberry GraphQL, SQLAlchemy async ORM, Redis, and MySQL.

Key paths:

- `backend/app/main.py`
  FastAPI application entry point. It mounts REST APIs under `/api/v1`, the GraphQL endpoint under `/graphql`, the AI assistant endpoints under `/chat/api`, and initializes Redis during application lifespan.

- `backend/app/api/`
  REST routers for datasets, tRNA entries, modifications, enzymes, publications, heatmaps, diseases, variants, tsRNA records, expression data, uploads, and workflow-related endpoints.

- `backend/app/api/v1/api.py`
  Aggregates REST routers and exposes them under a shared `/api/v1` prefix.

- `backend/app/graphql/`
  GraphQL schema, context, dataloaders, resolvers, and response types. Most database-facing pages use GraphQL queries through this layer.

- `backend/app/models/`
  SQLAlchemy ORM models corresponding to tModBase database tables, including datasets, tRNA entities, modification entries, enzymes, MODOMICS records, publications, reference tRNAs, disease records, variants, expression profiles, RMP, and tsRNA tables.

- `backend/app/services/`
  Domain service layer. This layer contains the main query, pagination, caching, transformation, heatmap, expression, and cross-table assembly logic used by both REST and GraphQL endpoints.

- `backend/app/agent/`
  Database-grounded AI assistant backend. It manages chat sessions, model configuration, retrieval planning, MySQL evidence extraction, RAG lookup, PubMed access, BLAST-based sequence search, and final answer synthesis.

- `backend/app/core/`
  Shared infrastructure for database connections, Redis, constants, error handling, and unified REST responses.

- `backend/app/loaders/`
  GraphQL dataloaders for batching repeated nested lookups.

- `backend/www/`
  Reference resources used by backend analysis and visualization workflows.

## Frontend

The frontend is located in `frontend/` and is implemented with Vue 3, Vite, TypeScript, Pinia, Vue Router, Element Plus, ECharts, VXE Table, and RNA visualization utilities.

Key paths:

- `frontend/src/main.ts`
  Vue application entry point.

- `frontend/src/App.vue`
  Root component.

- `frontend/src/router/index.ts`
  Frontend route definitions for home, dataset, tRNA, modification, enzyme, comparison, disease, variant, tsRNA, dynamics, download, tutorial, about, and AI assistant pages.

- `frontend/src/views/`
  Page-level Vue components. Major modules include dataset browsing, dataset detail, tRNA views, modification views, enzyme views, dynamic data, comparison, downloads, tutorial, and AI assistant UI.

- `frontend/src/views/ai-agent/AIAgent.vue`
  AI assistant chat interface with model selection, deep retrieval control, streaming response handling, evidence display, and local conversation state.

- `frontend/src/components/`
  Shared and domain-specific UI components, including navigation, common tables, heatmaps, pie charts, tRNA structure views, sequence cells, and chart components.

- `frontend/src/services/`
  Frontend API clients for REST and GraphQL requests.

- `frontend/src/stores/`
  Pinia stores for page state, table data, filters, pagination, charts, and downloads.

- `frontend/src/fornac/`
  RNA secondary-structure visualization code.

- `frontend/src/assets/`
  Static images and tutorial assets.

## Database

tModBase uses MySQL as its primary database. The database dump is not tracked in Git because it is large and deployment-specific. A local deployment should place the dump under `database/` before initialization.

Important table groups include:

- Dataset metadata: `dataset_entry`
- tRNA entities and per-dataset signals: `entity`
- Modification catalog: `modification_entry`
- Modification enzymes: `enzyme`, `modification_enzyme`
- MODOMICS records: `modomics`
- Publications: `publication`, `dataset_publication`, `enzyme_publication`
- Reference tRNAs: `hg38`, `mm39`, `sce`
- Position-level records: `position`
- Disease and variant records: `disease`, `snp`
- tsRNA records: `ts`, `ts_modification`
- LC-MS, RMP, and expression data: `lcms`, `rmp`, `rmp_de`, `trna_expression`, `trna_de`

## AI Assistant

The AI assistant is part of the tModBase application. It is designed to answer natural-language questions using database-backed evidence rather than free-form text generation alone.

The assistant can use:

- Structured MySQL retrieval over tModBase tables.
- Table schema and row evidence summaries.
- Document and semantic RAG indexes.
- PubMed search and PMID-based abstract retrieval.
- BLAST-based sequence lookup.
- LLM-based tool planning, answer synthesis, and response review.

The assistant backend is implemented in `backend/app/agent/`, while the frontend chat page is implemented in `frontend/src/views/ai-agent/AIAgent.vue`.

## Scripts

The `scripts/` directory contains helper scripts for local setup and service management:

- `env.sh`
  Defines project-local environment variables.

- `init_database.sh`
  Creates the MySQL database/user and imports the local database dump.

- `start_mysql.sh` / `stop_mysql.sh`
  Start and stop the local MySQL service.

- `start_redis.sh` / `stop_redis.sh`
  Start and stop the local Redis service.

- `start_backend.sh`
  Start the FastAPI backend.

- `start_frontend.sh`
  Start the Vite frontend development server.

- `start_ollama.sh` / `stop_ollama.sh`
  Start and stop the local Ollama service used by AI and embedding workflows.

- `rebuild_rag_embeddings.sh`
  Rebuild the semantic RAG embedding index.

- `build_blast_db.py`
  Build a BLAST database from tModBase sequence data.

- `stop_all.sh`
  Stop local services managed by the project scripts.

## Local Development

The project is intended to run with a project-local conda environment. A typical local workflow is:

```bash
cd tModBase_code_public
source scripts/env.sh
scripts/start_mysql.sh
scripts/init_database.sh
scripts/start_redis.sh
scripts/start_backend.sh
scripts/start_frontend.sh
```

The default service ports are:

- Frontend: `http://127.0.0.1:5173`
- Backend: `http://127.0.0.1:8000`
- GraphQL: `http://127.0.0.1:8000/graphql`
- MySQL: `127.0.0.1:3307`
- Redis: `127.0.0.1:6380`
- Ollama: `127.0.0.1:11434`

Database dumps, model files, generated indexes, runtime service data, and logs are not part of this repository and should be prepared separately.

## API Overview

The backend exposes both REST and GraphQL APIs.

REST:

```text
/api/v1/*
```

GraphQL:

```text
/graphql
```

AI assistant:

```text
/chat/api/*
```

The frontend communicates with these APIs through service modules in `frontend/src/services/`.

## Version-Control Notes

The repository intentionally excludes:

- conda environments;
- MySQL runtime data;
- Redis runtime data;
- database dump files;
- logs;
- frontend build output;
- `node_modules`;
- Ollama models;
- RAG indexes;
- BLAST indexes;
- generated result files.

These files are environment-specific or reproducible and should not be committed to source control.
