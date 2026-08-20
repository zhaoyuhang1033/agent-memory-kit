# Agent Memory Kit

Agent Memory Kit 是一个研究和实现 AI Agent 长期记忆能力的开源项目。

项目关注的不是如何再造一个通用 Agent Framework，而是如何构建一套清晰、可测试、
可扩展、可复用的 Memory System，让 AI Assistant 能够在多次对话之间保留真正有价值的
用户信息。

## 为什么做这个项目

大语言模型天然受到上下文窗口限制。一次对话中的内容不会自动成为可靠、可持续更新的
长期状态。

一个真正具有持续交互能力的 AI Assistant，需要能够区分：

- 当前对话中的临时信息；
- 相对稳定的用户事实；
- 用户的偏好与习惯；
- 用户正在推进的目标；
- 对未来交互仍有价值的历史事件。

Agent Memory Kit 希望探索这些信息如何从聊天中被识别，并完成从提取、存储、更新到
召回的完整生命周期。

## 项目要解决的问题

Memory Core 主要回答四个问题：

1. 什么信息值得长期记忆？
2. 一条 Memory 应该如何表示？
3. 新信息出现后，已有 Memory 应该如何变化？
4. 当前请求应该召回哪些 Memory？

完整流程为：

```text
Conversation Messages
  → Memory Extraction
  → Memory Candidate
  → Relation Classification
  → Conflict Resolution
  → Memory Storage / Update
  → Memory Recall
  → LLM Context Injection
```

## 第一版 Memory 类型

### Profile

相对稳定的用户事实，例如职业、技术背景或长期身份信息。

### Preference

用户的偏好、倾向、喜欢或不喜欢的事物。

### Goal

用户当前或长期希望实现的目标。

### Episodic

已经发生，并且可能对未来对话有价值的历史事件。

项目早期优先保证 Precision：宁可少记，也不要让大量无价值或不可靠的信息污染长期
记忆。

## Memory 生命周期

Memory 不是写入后永远不变的静态文本。随着用户状态发生变化，系统需要显式处理新旧
信息之间的关系：

```text
NEW         → CREATE
SAME        → IGNORE
SUPPLEMENT  → MERGE
UPDATE      → UPDATE
CONFLICT    → REVIEW
SUPERSEDE   → SUPERSEDE
```

LLM 可以参与语义判断并输出结构化建议，但不能直接修改数据库。所有数据校验、事务和
持久化操作都必须由应用代码控制。

Memory 更新也不应无痕覆盖旧数据。旧状态需要保留，以支持：

- Temporal Reasoning；
- Debugging；
- Evaluation；
- Audit；
- Memory Replay。

## 技术架构

### Frontend

- React
- TypeScript
- Vite

### Backend

- Python 3.12+
- FastAPI
- Pydantic
- SQLAlchemy 2.x Async
- Alembic

### Data and AI

- PostgreSQL
- SSE Streaming
- OpenAI-compatible LLM API

LangGraph 和 pgvector 暂不作为第一阶段依赖。只有当工作流编排或向量检索确实变得复杂
时再引入，Memory Core 本身保持 Framework-Agnostic。

## 项目路线图

### M1 — Multi-user Streaming Chat

建立可靠的多用户聊天和数据底座：

```text
M1A  Backend Foundation
M1B  User + Authentication
M1C  Conversation + Message Persistence
M1D  LLM Provider + SSE Chat
M1E  Minimal React Client + User Isolation Verification
```

### M2 — Memory Extraction

- Memory Data Model
- MemoryCandidate Schema
- Structured Output
- Extraction Prompt and Trigger
- Memory Inspector

### M3 — Memory Recall

- Memory Retriever
- Retrieval Ranking
- Prompt Injection
- Cross-conversation Recall

### M4 — Memory Resolution

- Relation Classification
- Merge / Update / Supersede
- Conflict Resolution
- Memory Events

### M5 / M6 — Evaluation and Advanced Retrieval

- 人工标注测试集
- Precision / Recall
- Prompt 与模型对比实验
- Embedding
- pgvector
- Hybrid Retrieval
- Ranking and Temporal Decay

## 当前进度

M1A — Backend Foundation、M1B — User + Authentication 与 M1C — Conversation +
Message Persistence 已完成：

- FastAPI Application Factory；
- Pydantic Settings；
- SQLAlchemy Async Engine 与 Session；
- PostgreSQL 开发配置；
- Alembic 异步迁移环境；
- Health API；
- pytest、Ruff、mypy 基础设施；
- PostgreSQL 集成测试。
- UUID User Model 与 Alembic Migration；
- Argon2id Password Hashing；
- Register、Login 与 Current User API；
- JWT Access Token；
- 统一认证错误响应与身份隔离测试。
- Conversation / Message 数据模型与无物理外键 Migration；
- Conversation CRUD、归档与 Cursor Pagination；
- Message History API 与跨用户访问隔离；
- Conversation 删除时显式事务清理 Message。

下一阶段是 M1D — LLM Provider + SSE Chat。

最新、最准确的开发进度以 [`docs/CURRENT_STATUS.md`](docs/CURRENT_STATUS.md) 为准。

## AI-Native 实践心得

这个项目不仅是在研究 Agent 的长期记忆，也是一次关于 AI-Native 软件开发方式的实践。

真正有价值的 AI-Native 开发，不只是让 AI 更快地生成代码，而是重新设计人、AI、文档、
代码和反馈之间的协作协议。

在这个项目中，我们逐渐形成了下面的协作方式：

```text
需求与原则  → docs
当前进度    → CURRENT_STATUS.md
重要取舍    → DECISIONS.md
工程约束    → AGENTS.md
真实实现    → code
阶段快照    → Git commit
即时讨论    → chat
```

Chat 适合探索问题、讨论方案和形成决策，但不应该成为项目唯一的长期记忆。真正需要跨
任务保存的信息，应当沉淀到仓库中，并能够被人和 AI 共同阅读、验证和更新。

因此，本项目采用“一个任务对应一个明确阶段或模块”的方式协作：

1. 在 Chat 中理解需求并讨论设计；
2. 阅读仓库文档和实际代码；
3. 在明确边界后实施和验证；
4. 更新 `CURRENT_STATUS.md`；
5. 必要时更新 `DECISIONS.md`；
6. 通过 Git Commit 保存阶段快照；
7. 新 Chat 从仓库中的项目记忆继续工作。

这种方式可以减少对超长聊天上下文的依赖，降低 Token 消耗，也让新的 Chat、Agent 或
项目参与者能够从可验证的真实状态继续，而不是依赖某个模型“还记得之前聊过什么”。

这与 Agent Memory Kit 研究的问题高度一致：

> 什么信息值得长期保存，应该存在哪里，何时更新，以及未来如何准确召回。

在开发一套 Agent Memory System 的同时，我们也在用同样的思想构建人与 AI 之间的
长期协作记忆。

## 项目文档

- [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md)：产品需求与验收标准
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)：整体软件架构
- [`docs/MEMORY_DESIGN.md`](docs/MEMORY_DESIGN.md)：Memory 模型与生命周期设计
- [`docs/DECISIONS.md`](docs/DECISIONS.md)：架构决策记录
- [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md)：开发规范与推荐流程
- [`docs/CURRENT_STATUS.md`](docs/CURRENT_STATUS.md)：当前进度和下一步任务
- [`backend/README.md`](backend/README.md)：后端环境、运行和验证指南

## 工程原则

- 第一版保持小而可运行；
- Memory Core 保持 Framework-Agnostic；
- 使用显式 Schema 和强类型模型；
- 数据库、LLM 和 Streaming I/O 优先使用 Async；
- 所有用户数据必须严格隔离；
- LLM 不直接修改数据库；
- 重要业务规则不能全部隐藏在 Prompt 中；
- 重要架构决策必须被记录；
- 每个 Milestone 完成后更新项目状态。

## License

License 尚未确定。
