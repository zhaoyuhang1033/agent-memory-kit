# Agent Memory Kit — 架构决策记录

本文件用于记录重要 Architecture Decision 以及背后的原因。

---

## ADR-001 — Backend 使用 Python

**Status：** Accepted

### Decision

Backend 使用 Python 3.12+ 与 FastAPI。

### Reason

本项目本身也承担练习 Python AI Engineering Ecosystem 的目标。

后续 Memory 系统可以自然接入：

- LangGraph
- LangChain Ecosystem
- Pydantic
- Python Evaluation Tooling
- AI Research / Example Code

### Consequence

Frontend 与 Backend 使用不同语言。

这是有意接受的成本，因为 Python Learning 本身就是项目目标之一。

---

## ADR-002 — 使用 FastAPI 而不是 Django

**Status：** Accepted

### Decision

使用 FastAPI。

### Reason

Backend 的主要工作负载为：

```text
HTTP API
SSE
Async I/O
LLM Call
Structured Output
AI Workflow
```

FastAPI 更轻量，也更适合此类项目。

---

## ADR-003 — 使用 PostgreSQL

**Status：** Accepted

### Decision

主数据库使用 PostgreSQL。

### Reason

项目需要保存：

- users
- conversations
- messages
- memories
- memory events
- memory versions

而且后续可以自然演进到 pgvector。

---

## ADR-004 — v0.1 不引入 Vector Database

**Status：** Accepted

### Decision

第一阶段不引入：

- pgvector
- Milvus
- Qdrant
- 其他独立 Vector DB

### Reason

第一阶段真正需要研究的是：

```text
Memory Extraction
Memory Lifecycle
Memory Injection
```

而不是大规模 Retrieval。

Memory 数量较少时，普通数据库查询足够。

---

## ADR-005 — Chat Streaming 使用 SSE

**Status：** Accepted

### Decision

Assistant Streaming 使用 Server-Sent Events。

### Reason

第一阶段主要是 Server → Client 单向流式输出。

SSE 足够简单且符合需求。

只有未来存在强 Bidirectional Realtime Requirement 时再考虑 WebSocket。

---

## ADR-006 — M1 不强制引入 LangGraph

**Status：** Accepted

### Decision

Chat Runtime 与基础 Memory Core 首先使用普通 Python Service 实现。

### Reason

过早引入 LangGraph 容易把项目变成 Framework Tutorial。

只有当 Memory Workflow 出现：

```text
状态
分支
冲突
重试
可恢复执行
```

等需求后，再引入 LangGraph。

---

## ADR-007 — Memory Core 保持 Framework-Agnostic

**Status：** Accepted

### Decision

以下组件不能依赖 LangGraph 才能工作：

```text
MemoryExtractor
MemoryResolver
MemoryRetriever
MemoryStore
```

### Reason

这样可以提升：

- Testability
- Reusability
- Maintainability
- Future Adapter Capability

---

## ADR-008 — LLM 不直接修改 Database

**Status：** Accepted

### Decision

LLM 只负责输出结构化 Decision。

Application Code 负责 Validation 与 Persistence。

示例：

```json
{
  "relation": "SUPERSEDE",
  "action": "SUPERSEDE",
  "target_memory_id": "mem_123"
}
```

Database Transaction 由代码执行。

### Reason

保证：

- Deterministic Behavior
- Auditability
- Safety
- Testability

---

## ADR-009 — Memory 更新保留 History

**Status：** Accepted

### Decision

Memory 发生变化时，优先把旧 Memory 标记为 `superseded`。

不进行不可追踪的直接覆盖。

### Reason

支持：

- Temporal Reasoning
- Debugging
- Evaluation
- Audit
- Memory Replay

---

## ADR-010 — M1 Authentication 使用 Argon2id 与短期 JWT

**Status：** Accepted

### Decision

M1B 的认证方案使用：

- `pwdlib` 的推荐 Argon2 实现保存密码 Hash；
- HS256 签名的 JWT Access Token；
- Access Token 默认有效期为 30 分钟；
- JWT `sub` 保存 User UUID；
- `/auth/me` 根据 `sub` 回查数据库中的 User；
- 登录 API 使用 JSON Request Body。

第一版不实现 Refresh Token、Token Blacklist、Logout、OAuth 和邮箱验证。

### Reason

该方案满足 MVP 的注册、登录和用户身份隔离需求，同时保持实现简单。短期 Token 限制泄漏
后的有效窗口；数据库回查保证已删除的用户不能继续仅凭旧 Token 访问系统。

### Consequence

- JWT Secret 必须通过环境变量提供，不能提交到 Git；
- Access Token 过期后用户需要重新登录；
- 服务重启不影响已签发 Token，但更换 JWT Secret 会使旧 Token 全部失效；
- 如果未来需要长期会话，再单独设计 Refresh Token Rotation 与撤销策略。

---

## ADR-011 — 业务表不使用数据库物理外键

**Status：** Accepted

### Decision

项目业务表之间不创建数据库物理外键（`FOREIGN KEY`），包括但不限于：

```text
conversations.user_id
messages.user_id
messages.conversation_id
memories.user_id
memory_events.memory_id
```

表之间仍然保留明确的 UUID 归属字段。逻辑关联和数据完整性由 Application Code 维护：

- Repository Query 显式携带 Owner 条件；
- Service 在写入前验证关联资源和 Ownership；
- 关联字段只能来自认证上下文或已验证的服务端对象，不能信任客户端传入的 Owner；
- 删除聚合数据时，在同一事务中按明确顺序清理关联记录；
- Integration Test 验证跨用户隔离、关联写入和删除完整性。

SQLAlchemy Relationship 可以作为对象导航工具，但不能被视为完整性保证。没有明确需要时，
优先使用显式 Repository Query，避免隐式加载绕过 User Scope。

### Reason

物理外键能提供数据库级引用完整性，但也会增加表结构演进、数据修正、批量迁移、删除顺序
和实验性 Schema 调整的复杂度。本项目处于快速研究和迭代阶段，选择由应用层显式控制关联
规则，以降低数据表修改成本并保持业务行为可测试。

### Consequence

- 数据库不会自动阻止孤立记录，应用代码必须承担完整性责任；
- 不使用 `ON DELETE CASCADE`，所有关联删除必须由 Service 显式执行；
- 用户级表原则上直接保存 `user_id`，以便所有 Query 强制 User Scope；
- Repository 不提供容易绕过 Owner 的通用读取方法；
- 数据修复脚本和后台任务也必须复用相同的归属与事务规则；
- 如果未来出现应用层无法可靠维护完整性的场景，需要重新评估本决策。

---

## ADR-012 — Memory Extraction 按 Conversation 延迟合并

**Status：** Accepted

### Decision

Assistant Message 完成落库时，在同一事务中调度一个以 Conversation 为单位的持久化提取
任务。每个 Conversation 只保留一个 Job 与处理游标；缓冲窗口内的新消息更新其执行时间。

独立 Worker 使用 PostgreSQL `FOR UPDATE SKIP LOCKED` 获取任务。同一 Conversation 串行，
不同 Conversation 可以并行。任务启动时固定已完成 Message 的高水位，处理中出现的新消息
留给下一次任务。

### Reason

- Memory Extraction 不增加 SSE 响应延迟；
- 连续消息可以合并，减少 LLM 调用和碎片记忆；
- PostgreSQL Job 支持重试、租约和进程重启恢复；
- M2 不需要提前引入 Redis、MQ 或 LangGraph。

### Consequence

- API 与 Memory Worker 必须作为两个进程运行；
- Memory 在短暂延迟后最终一致，而不是消息落库后立即可见；
- 提取上下文边界是 Conversation，Memory 归属边界仍然是 User；
- M2 仅创建 Memory，重复、冲突、合并和取代由 M4 Resolver 处理。
