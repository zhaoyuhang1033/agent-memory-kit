# Agent Memory Kit — 软件设计架构文档

## 1. 架构目标

项目架构应优先支持快速实验，同时避免一开始就过度工程化。

主要目标：

- 模块边界清晰
- 本地开发简单
- 支持 Async LLM Streaming
- 严格 User Data Isolation
- Memory 模块易于测试
- 后续可以自然引入 LangGraph

## 2. 总体架构

```text
┌────────────────────────────┐
│      React Web Client      │
│                            │
│ Chat / Conversations       │
│ Memory Inspector           │
└─────────────┬──────────────┘
              │ HTTP / SSE
              ▼
┌────────────────────────────┐
│          FastAPI           │
│                            │
│ Auth API                   │
│ Conversation API           │
│ Chat API                   │
│ Memory API                 │
└─────────────┬──────────────┘
              │
       ┌──────┴───────┐
       ▼              ▼
┌──────────────┐  ┌──────────────┐
│ Chat Service │  │ Memory Core  │
└──────┬───────┘  └──────┬───────┘
       │                  │
       ▼                  ├─ Extractor
┌──────────────┐          ├─ Resolver
│ LLM Provider │          ├─ Retriever
└──────────────┘          └─ Store
       │                  │
       └──────────┬───────┘
                  ▼
           ┌────────────┐
           │ PostgreSQL │
           └────────────┘
```

## 3. 前端架构

推荐：

```text
React
TypeScript
Vite
React Router
TanStack Query
Ant Design / Tailwind
```

主要页面：

```text
/login
/register
/chat/:conversationId
/memories
/settings
```

主要组件：

```text
ConversationList
ChatWindow
MessageList
ChatInput
StreamingMessage
MemoryPanel
MemoryCard
```

## 4. 后端架构

推荐：

```text
FastAPI
Pydantic
SQLAlchemy 2.x Async
asyncpg
Alembic
PyJWT / python-jose
httpx
pytest
```

建议目录：

```text
backend/
├── app/
│   ├── main.py
│   ├── api/
│   │   └── v1/
│   │       ├── auth.py
│   │       ├── users.py
│   │       ├── conversations.py
│   │       ├── chat.py
│   │       └── memories.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   └── exceptions.py
│   ├── db/
│   │   ├── base.py
│   │   ├── session.py
│   │   └── models/
│   ├── schemas/
│   │   ├── auth.py
│   │   ├── conversation.py
│   │   ├── chat.py
│   │   └── memory.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── conversation_service.py
│   │   ├── chat_service.py
│   │   ├── llm_service.py
│   │   └── memory/
│   │       ├── extractor.py
│   │       ├── resolver.py
│   │       ├── retriever.py
│   │       ├── store.py
│   │       └── manager.py
│   ├── repositories/
│   └── graph/
│       └── memory_graph.py
├── tests/
├── alembic/
└── pyproject.toml
```

## 5. 数据模型

### users

```text
id
email
password_hash
created_at
updated_at
```

### conversations

```text
id
user_id
title
status
created_at
updated_at
```

### messages

```text
id
conversation_id
role
content
status
created_at
```

Role：

- `user`
- `assistant`
- `system`

Status：

- `pending`
- `streaming`
- `completed`
- `failed`

### memories

```text
id
user_id
source_conversation_id
extraction_job_id
source_message_ids
type
subject
content
structured_value
confidence
importance
reason
status
valid_from
valid_until
created_at
updated_at
```

### memory_extraction_jobs

每个 Conversation 保留一个持久化任务与增量处理游标：

```text
id
user_id
conversation_id
last_processed_at
status
run_after
attempt_count
lease_expires_at
last_error
created_at
updated_at
```

Status：`idle / pending / processing / failed`。

### memory_events

Resolver 阶段引入：

```text
id
memory_id
action
before_value
after_value
reason
created_at
```

## 6. API 设计

统一前缀：

```text
/api/v1
```

### Auth

```text
POST /auth/register
POST /auth/login
GET  /auth/me
```

### Conversation

```text
GET    /conversations
POST   /conversations
GET    /conversations/{id}
PATCH  /conversations/{id}
DELETE /conversations/{id}
```

### Message

```text
GET /conversations/{id}/messages
```

### Chat

```text
POST /conversations/{id}/messages
```

响应使用 SSE。

示例：

```text
event: message.start
data: {"message_id":"msg_123"}

event: message.delta
data: {"delta":"你好"}

event: message.delta
data: {"delta":"，很高兴见到你"}

event: message.done
data: {"message_id":"msg_123"}
```

### Memory

```text
GET    /memories
GET    /memories/{id}
DELETE /memories/{id}
```

后续：

```text
PATCH /memories/{id}
POST  /memories/{id}/feedback
```

## 7. Chat 请求流程

```text
1. Authentication
2. 校验 Conversation Ownership
3. 持久化 User Message
4. 加载 Conversation Context
5. Recall Relevant Memory
6. 构造 LLM Messages
7. 启动 LLM Stream
8. SSE 转发 Token
9. 持久化 Assistant Message
10. 触发 Memory Extraction
```

M2 中，步骤 9 与 Extraction Job 调度在同一个数据库事务中提交。提取本身不在 SSE 请求
内执行，而是由独立 Worker 延迟处理，因此 Worker 停止不会阻塞聊天服务。

## 8. Memory Workflow

M2 当前流程：

```text
Assistant Message Completed
        ↓ same transaction
Schedule / Coalesce Conversation Job
        ↓ delayed polling
PostgreSQL Lease (SKIP LOCKED)
        ↓ fixed high-water range
Memory Extractor
        ↓ Pydantic validation
Memory Store + Provenance
        ↓
Advance Cursor / Retry on Failure
```

同一 Conversation 串行处理，不同 Conversation 可以通过 asyncio 或多个 Worker 进程并行。

后续：

```text
Conversation
    ↓
Extract Candidate
    ↓
Find Related Memories
    ↓
Classify Relation
    ↓
Resolve Action
    ↓
Persist Memory Event
    ↓
Update Memory
```

## 9. LangGraph 边界

LangGraph 负责流程编排，不负责承载全部业务逻辑。

推荐：

```text
Extract
  ↓
Retrieve Existing
  ↓
Resolve
  ↓
Persist
```

不推荐：

```text
所有业务规则直接写死在 Graph Node 中
```

Memory Core 中的 Service 应该可以脱离 LangGraph 独立调用。

## 10. Security

- Password 使用现代 Hash 算法。
- 使用 JWT Authentication。
- 所有用户级资源必须验证 Ownership。
- API Key 不进入日志。
- 完整 LLM Request 日志默认关闭；开启调试时 Authorization 仍必须脱敏。
- 普通用户不能看到内部 Prompt。
- LLM Structured Output 必须先经过 Pydantic Validation 再持久化。
- Memory Extractor 不保存凭据，也不推断用户未确认的敏感属性。

## 11. Testing

### Unit Test

重点：

- Memory Extraction Parsing
- Resolver Decision
- Retrieval Ranking
- User Access Control

### Integration Test

重点：

- Auth
- Conversation Ownership
- Message Persistence
- SSE Completion
- Cross-conversation Memory Recall

## 12. Deployment

第一版本地环境：

```text
frontend
backend
memory-worker
postgres
```

PostgreSQL 使用 Docker Compose。

开发阶段 Frontend / Backend 可以直接运行在宿主机。
