# Agent Memory Kit — 当前进度

## 当前阶段

**Stage：** Project Initialization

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

- [ ] 初始化 Repository Structure
- [ ] 初始化 React Frontend
- [ ] 初始化 FastAPI Backend
- [ ] 增加 Application Config
- [ ] 增加 PostgreSQL Docker Compose
- [ ] 配置 SQLAlchemy Async Engine
- [ ] 配置 Alembic
- [ ] 增加 `/health`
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

## 下一步推荐任务

优先初始化 Backend Foundation：

```text
FastAPI
Pydantic Settings
SQLAlchemy Async
Alembic
PostgreSQL
pytest
GET /health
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
