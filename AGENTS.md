# Agent Memory Kit

## 项目概述

Agent Memory Kit 是一个用于研究和实现 AI Agent 长期记忆能力的开源项目。

项目重点关注完整的记忆生命周期：

- 记忆提取（Memory Extraction）
- 记忆分类（Memory Classification）
- 记忆存储（Memory Storage）
- 记忆冲突处理（Memory Conflict Resolution）
- 记忆更新（Memory Update）
- 记忆召回（Memory Recall）
- 记忆注入 LLM 上下文（Memory Injection）

本项目第一阶段的目标不是构建一个通用 Agent Framework，而是构建一个清晰、可测试、可扩展、可复用的 Memory System。

## 技术栈

### 前端

- React
- TypeScript
- Vite
- Ant Design 或 Tailwind CSS

### 后端

- Python 3.12+
- FastAPI
- Pydantic
- SQLAlchemy 2.x
- Alembic

### 数据存储

- PostgreSQL

后续如有必要，可引入 pgvector 支持向量检索。

### AI / Agent

- OpenAI-compatible LLM API
- LangGraph

只有当工作流编排确实变得复杂时再引入 LangGraph。

Memory Core 的核心业务逻辑不应该依赖 LangGraph。

## 开始编码前

先阅读 `docs/` 目录下与当前任务相关的文档。

重要文档：

- `docs/REQUIREMENTS.md`
- `docs/ARCHITECTURE.md`
- `docs/MEMORY_DESIGN.md`
- `docs/DECISIONS.md`
- `docs/DEVELOPMENT.md`
- `docs/CURRENT_STATUS.md`

## 工程原则

1. 第一版保持小而可运行。
2. 没有明确需求之前，不提前引入复杂基础设施。
3. Memory Core 尽量保持 framework-agnostic。
4. LLM 可以做语义判断，但数据库持久化必须由应用代码控制。
5. 不允许 LLM 直接修改数据库。
6. 优先使用显式 Schema 和强类型模型。
7. 数据库、LLM、Streaming 等 I/O 操作优先使用 async。
8. 不要把重要业务规则全部藏在 Prompt 中。
9. 重要架构决策需要记录到 `docs/DECISIONS.md`。
10. 完成一个 Milestone 后，需要更新 `docs/CURRENT_STATUS.md`。

## 编码规范

### Python

- 使用 Python type hints。
- API Request / Response 与 LLM Structured Output 使用 Pydantic Model。
- Service 职责保持单一。
- 避免出现超大的 `main.py` 或单个 Service 文件。
- 合适场景使用 FastAPI dependency injection。
- Route Handler 中不承载核心业务逻辑。

### Database

- 数据库结构变更必须通过 Alembic migration。
- 业务表之间不使用数据库物理外键（FOREIGN KEY）；使用显式归属字段、Repository 查询、
  Service 校验和事务维护逻辑关联与数据完整性。
- 删除具有关联数据的资源时，必须由 Service 在同一事务中显式清理关联记录；不能依赖
  数据库级联删除。
- 所有用户级数据必须包含 `user_id`，或具备清晰的用户归属链路。
- 所有读取用户数据的 Query 必须保证用户隔离。
- Memory 更新尽量保留历史状态，不进行不可追踪的覆盖。

### API

- API Route 保持轻量。
- 对外 API 使用 `/api/v1` 前缀。
- 第一版 LLM Streaming 使用 SSE。
- 错误返回采用统一结构。

### Memory

Memory 操作需要显式建模。

常见 Action：

- `CREATE`
- `UPDATE`
- `MERGE`
- `SUPERSEDE`
- `IGNORE`
- `DELETE`

常见 Relation：

- `NEW`
- `SAME`
- `SUPPLEMENT`
- `UPDATE`
- `CONFLICT`
- `SUPERSEDE`

## v0.1 Definition of Done

满足以下条件后，视为 v0.1 完成：

1. 用户可以注册和登录。
2. 用户可以创建多个 Conversation。
3. Message 可以持久化。
4. Assistant 使用 SSE 流式输出。
5. 系统可以从 Conversation 中提取长期 Memory Candidate。
6. Memory 按 User 隔离存储。
7. 新 Conversation 可以召回用户历史 Memory。
8. 用户可以查看系统当前保存了哪些 Memory。
