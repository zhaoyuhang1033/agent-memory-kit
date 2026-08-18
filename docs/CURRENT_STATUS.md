# Agent Memory Kit — 当前进度

## 当前阶段

**Stage：** M1 — Backend Foundation Completed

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
- [ ] 增加 users table
- [ ] 实现 Register
- [ ] 实现 Login
- [ ] 实现 JWT Authentication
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

## 下一步推荐任务

开始 M1B — User + Authentication：

```text
User Model
→ Initial Alembic Migration
→ Password Hashing
→ Register
→ Login
→ JWT Authentication
→ Current User
→ User Isolation Tests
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
