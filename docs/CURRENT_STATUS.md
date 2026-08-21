# Agent Memory Kit — 当前进度

## 当前阶段

**Stage：** M2 — Memory Extraction Completed

**Target Milestone：** M3 — Memory Recall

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
- [x] 初始化 React Frontend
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
- [x] 增加 conversations table
- [x] 增加 messages table
- [x] 实现 Conversation API
- [x] 实现 Message History API
- [x] 增加 LLM Provider Abstraction
- [x] 实现 SSE Chat Endpoint
- [x] 持久化 User Message
- [x] 持久化 Assistant Message
- [x] 实现基础 React Chat Page
- [x] 验证不同 User 的数据隔离

## 尚未开始

### M2 — Memory Extraction

- [x] Memory Data Model
- [x] MemoryCandidate Schema
- [x] MemoryExtractor
- [x] Structured Output
- [x] Extraction Prompt
- [x] Extraction Trigger
- [x] Memory Inspector UI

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

M1B 完成时 PostgreSQL 位于 `20260819_0001` head；Conversation Ownership 与完整访问隔离
已在后续 M1C 中实现和验证。

## 已完成：M1C — Conversation + Message Persistence

- Conversation 与 Message ORM Model
- 无物理外键的 `20260819_0002` Alembic Migration
- Conversation Create / List / Get / Update / Delete API
- Active / Archived 状态管理
- Base64 URL-safe Cursor Pagination
- Message History API
- Repository Query 强制 User Scope
- Conversation 删除时显式事务清理 Message
- 跨用户 Conversation / Message 访问隔离
- 数据库级零 Foreign Key 验证

验证结果：

```text
pytest: 24 passed（默认测试）
pytest -m integration: 8 passed（真实 PostgreSQL）
ruff: passed
mypy: passed
alembic check: no new upgrade operations
alembic downgrade SQL generation: passed（未在远程数据库执行破坏性 downgrade）
```

真实 PostgreSQL 当前保持在 `20260819_0002` head。Message 写入、Assistant 状态转换和
Conversation 活跃时间更新将在 M1D Chat Streaming 中实现。

## 已完成：M1D — LLM Provider + SSE Chat

- OpenAI-compatible Streaming LLM Provider 与可替换 Protocol
- `POST /api/v1/conversations/{id}/messages` SSE Chat API
- `message.start`、`message.delta`、`message.done`、`message.error` 事件
- User Message 在调用 LLM 前持久化
- Assistant Message `streaming -> completed / failed` 状态转换
- LLM 失败时保留已收到的部分响应
- 最近 50 条已完成 Message 作为 Conversation Context
- Chat 写入与读取继续强制 User Scope
- Chat 活动显式更新 Conversation `updated_at`

验证结果：

```text
pytest: 27 passed（默认测试）
ruff: passed
mypy app tests: passed
DeepSeek real streaming connectivity: passed（使用本地忽略的 connection_info 凭据）
integration: 本机 PostgreSQL 未运行，11 个测试未执行完成
```

## 已完成：M1E — React Chat Frontend

- React 19 + TypeScript + Vite 前端工程
- 注册、登录、Token 本地会话与退出登录
- Conversation 创建、选择、归档和删除
- Message History 加载与状态展示
- Fetch Stream 解析 SSE Chat Event
- User / Assistant 乐观消息显示与流式增量更新
- Desktop / Mobile 响应式 Chat UI
- FastAPI 本地开发 CORS 配置
- 前端 API Base URL 环境配置

验证结果：

```text
frontend build: passed
frontend lint: passed
backend pytest: 28 passed（默认测试）
backend ruff: passed
backend mypy: passed
```

M1 — Multi-user Streaming Chat 的代码范围已完成。进入 M2 前，应在本地 PostgreSQL 启动后执行完整集成测试和一次浏览器端到端联调。

## 已完成：M2 — Memory Extraction

- Memory 与 Conversation-scoped Extraction Job 数据模型及 Alembic Migration
- 高精度优先的 Extraction Prompt 与 Pydantic Structured Output 校验
- Assistant Message 成功落库时，在同一事务中合并延迟提取任务
- PostgreSQL `SKIP LOCKED` 租约、固定高水位、失败退避和增量处理游标
- 独立 Memory Worker，不依赖 Redis、MQ 或 LangGraph
- User-scoped Memory Inspector API、软删除与 React 记忆库页面
- Conversation 删除时显式清理未完成的 Extraction Job
- Memory Provenance：来源 Conversation、Extraction Job、消息窗口与提取理由
- Inspector 展示来源会话、来源消息数量和提取理由
- Prompt 拒绝秘密与未经确认的敏感属性，并限制每次最多 5 条 Candidate

验证结果：

```text
backend pytest: 34 passed（默认测试）
backend ruff: passed
backend mypy: passed
frontend lint: passed
frontend build: passed（Node 22.11 低于 Vite 建议的 22.12，但构建成功）
```

真实 PostgreSQL 集成测试与 Migration Upgrade 尚未在本轮执行；启用 M2 前需要把数据库升级
到 `20260821_0004`，并单独启动 `python -m app.services.memory.worker`。

## 下一步推荐任务

开始 M3 — Memory Recall：

```text
MemoryRetriever
→ 简单 Ranking
→ Prompt Injection
→ Cross-conversation Test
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
