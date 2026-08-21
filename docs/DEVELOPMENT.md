# Agent Memory Kit — 开发说明

## 1. Repository Layout

推荐 Monorepo：

```text
agent-memory-kit/
├── AGENTS.md
├── frontend/
├── backend/
├── docs/
│   ├── REQUIREMENTS.md
│   ├── ARCHITECTURE.md
│   ├── MEMORY_DESIGN.md
│   ├── DECISIONS.md
│   ├── DEVELOPMENT.md
│   └── CURRENT_STATUS.md
├── docker-compose.yml
└── README.md
```

## 2. Local Dependencies

建议：

```text
Node.js 20+
pnpm
Python 3.12+
uv / Poetry
PostgreSQL 16+
Docker
```

如果项目没有其他约束，Python Dependency Management 优先使用 `uv`。

## 3. Backend Setup

```bash
cd backend

uv venv
uv sync
```

启动：

```bash
uv run uvicorn app.main:app --reload
```

Health：

```text
GET /health
```

期望：

```json
{
  "status": "ok"
}
```

## 4. Database

启动 PostgreSQL：

```bash
docker compose up -d postgres
```

运行 Migration：

```bash
cd backend

uv run alembic upgrade head
```

创建 Migration：

```bash
uv run alembic revision --autogenerate -m "add memories table"
```

## 5. Frontend Setup

```bash
cd frontend

pnpm install
pnpm dev
```

推荐环境变量：

```text
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

## 6. Backend Environment Variables

示例：

```text
APP_ENV=development
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/agent_memory
JWT_SECRET=change-me
LLM_API_KEY=...
LLM_BASE_URL=...
LLM_MODEL=...
LLM_LOG_REQUESTS=false
MEMORY_EXTRACTION_DELAY_SECONDS=15
MEMORY_WORKER_POLL_SECONDS=2
MEMORY_WORKER_BATCH_SIZE=10
```

`.env` 不进入 Git。

需要提供：

```text
.env.example
```

## 7. 推荐开发顺序

### Phase 1

```text
FastAPI 初始化
↓
PostgreSQL
↓
SQLAlchemy
↓
Alembic
↓
Health API
```

### Phase 2

```text
User Model
↓
Register
↓
Login
↓
JWT
↓
Current User
```

### Phase 3

```text
Conversation
↓
Message
↓
Conversation API
```

### Phase 4

```text
LLM Provider
↓
Streaming
↓
SSE
↓
Message Persistence
```

### Phase 5

```text
Memory Model
↓
Memory Extractor
↓
Conversation-scoped Extraction Job
↓
Memory Worker
↓
Memory Inspector
```

### M2 Worker 本地启动

Memory Extraction 使用独立进程。在另一个终端中进入 `backend` 后运行：

```bash
uv run python -m app.services.memory.worker
```

如果使用项目虚拟环境，也可以运行：

```powershell
.\.venv\Scripts\python.exe -m app.services.memory.worker
```

仅启动 FastAPI 时聊天仍可工作，提取任务会保存在 PostgreSQL 中等待 Worker 恢复。启用
M2 前必须先执行 `alembic upgrade head`；当前 Migration Head 为 `20260821_0004`。

需要检查完整 LLM 请求体时，可在本地 `.env` 临时设置：

```text
LLM_LOG_REQUESTS=true
```

日志包含完整对话内容，但 Authorization 会被脱敏。调试结束后应恢复为 `false`。

### Phase 6

```text
Memory Retriever
↓
Context Injection
↓
Cross-conversation Memory
```

### Phase 7

```text
Resolver
↓
Conflict / Update / Supersede
↓
Memory Event
```

## 8. Testing

Backend：

```bash
uv run pytest
```

Frontend：

```bash
pnpm test
```

公开发布前补充：

- lint
- format
- type check
- integration tests

## 9. Git Workflow

Branch 示例：

```text
feat/auth
feat/chat-stream
feat/memory-extractor
feat/memory-recall
feat/memory-resolver
fix/sse-disconnect
```

Commit 示例：

```text
feat(auth): add JWT login flow
feat(chat): support SSE streaming responses
feat(memory): add structured memory extraction
```

## 10. Codex 使用流程

Codex 开始一个任务之前：

1. 阅读 `AGENTS.md`
2. 阅读 `docs/CURRENT_STATUS.md`
3. 阅读当前任务对应的设计文档
4. 修改前先检查现有代码
5. 只完成当前 Milestone 范围内的需求
6. 运行相关 Test
7. 总结改动
8. Milestone 完成后更新 `docs/CURRENT_STATUS.md`

如果产生新的 Architecture Decision，需要同步更新：

```text
docs/DECISIONS.md
```

## 11. 一个合格的 Coding Agent Change

一次好的修改应该：

- 符合已有架构
- 不引入无关 Dependency
- 类型明确
- 重要业务逻辑有测试
- 正确处理 Failure State
- 保证 User Isolation
- 不偷偷改变已经写进文档的行为
