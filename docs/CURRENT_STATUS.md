# Agent Memory Kit — 当前进度

## 当前阶段

**Stage：** M1B — User + Authentication Completed

**Target Milestone：** M1 — Multi-user Streaming Chat

## 已确定技术选型

### Frontend

- React
- TypeScript
- Vite

### Backend

- Python 3.12+
- FastAPI
- Pydantic
- SQLAlchemy 2.x
- Alembic

### Database

- PostgreSQL

### Streaming

- SSE

### AI

- OpenAI-compatible LLM API

### Later

- LangGraph
- pgvector

## 当前目标

先完成最小 Chat Loop：

```text
User
  ↓
Login
  ↓
Conversation
  ↓
Message
  ↓
LLM
  ↓
SSE Stream
  ↓
Persist Messages
```

## M1 Checklist

- [x] 初始化 Repository Structure
- [ ] 初始化 React Frontend
- [x] 初始化 FastAPI Backend
- [x] 增加 Application Config
- [x] 增加 PostgreSQL Docker Compose
- [x] 配置 SQLAlchemy Async Engine
- [x] 配置 Alembic
- [x] 增加 `/health`
- [x] 增加 users table
- [x] 实现 Register
- [x] 实现 Login
- [x] 实现 JWT Authentication
- [ ] 增加 conversations table
- [ ] 增加 messages table
- [ ] 实现 Conversation API
- [ ] 实现 Message History API
- [ ] 增加 LLM Provider Abstraction
- [ ] 实现 SSE Chat Endpoint
- [ ] 持久化 User Message
- [ ] 持久化 Assistant Message
- [ ] 实现基础 React Chat Page
- [ ] 验证不同 User 的数据隔离

## 尚未开始

### M2 — Memory Extraction

- [ ] Memory Data Model
- [ ] MemoryCandidate Schema
- [ ] MemoryExtractor
- [ ] Structured Output
- [ ] Extraction Prompt
- [ ] Extraction Trigger
- [ ] Memory Inspector UI

### M3 — Memory Recall

- [ ] MemoryRetriever
- [ ] Retrieval Ranking
- [ ] Prompt Injection
- [ ] Cross-conversation Test

### M4 — Memory Resolver

- [ ] Relation Classification
- [ ] Update
- [ ] Merge
- [ ] Supersede
- [ ] Memory Events

## 已完成：M1A — Backend Foundation

- FastAPI Application Factory 与统一 API Router
- Pydantic Settings 环境配置
- SQLAlchemy 2.x Async Engine、Session Factory 与请求级 Session Dependency
- PostgreSQL 16 Docker Compose 开发配置
- Alembic Async Migration Environment
- `GET /health` Liveness API
- pytest、Ruff、mypy 基础配置
- PostgreSQL `SELECT 1` 集成测试

验证结果：

```text
pytest: 3 passed（默认测试）
pytest -m integration: 1 passed（使用本地忽略提交的连接配置）
ruff: passed
mypy: passed
```

当前开发环境未提供 Docker CLI，因此 `docker-compose.yml` 已完成但尚未在本机执行验证。

## 已完成：M1B — User + Authentication

- UUID User Model 与首份 Alembic Migration
- email 规范化与数据库唯一约束
- Argon2id Password Hashing
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- HS256 JWT Access Token
- `GET /api/v1/auth/me`
- 统一 Authentication / Validation Error Response
- Current User FastAPI Dependency
- 两个用户 Token 身份隔离集成测试

验证结果：

```text
pytest: 16 passed（默认测试）
pytest -m integration: 4 passed（真实 PostgreSQL）
ruff: passed
mypy: passed
alembic upgrade head: passed
alembic downgrade SQL generation: passed（未在远程数据库执行破坏性 downgrade）
```

真实 PostgreSQL 当前保持在 `20260819_0001` head。完整的 Conversation 数据隔离将在 M1C
实现 Conversation Ownership 后验证。

## 下一步推荐任务

开始 M1C — Conversation + Message Persistence：

```text
Conversation Model
→ Message Model
→ Alembic Migration
→ Conversation CRUD
→ Message History API
→ Conversation Ownership
→ Cross-user Access Tests
```

当前阶段不要引入：

```text
LangGraph
pgvector
Redis
MQ
```

## 维护原则

完成一个有意义的 Milestone 后更新本文件。

本文件只记录：

```text
现在做到哪
下一步做什么
还有什么没做
```

长期稳定的设计知识放到其他 docs 文档中。
