# Agent Memory Kit — 需求文档

## 1. 项目背景

大语言模型天然受到上下文窗口限制，并不会自动形成可靠的长期用户状态。

一个真正有持续交互能力的 AI Assistant，需要能够区分：

- 临时聊天上下文
- 用户长期事实
- 用户偏好
- 用户当前目标
- 与未来对话相关的历史事件

Agent Memory Kit 的目标，是研究并实现这些 Memory 从提取、存储、更新到召回的完整流程。

## 2. 产品目标

构建一个支持多用户的 LLM Chat 应用。

系统可以：

1. 从用户聊天中自动提取长期 Memory。
2. 将 Memory 按用户进行持久化。
3. 在新的 Conversation 中召回相关 Memory。
4. 通过 Memory 影响后续 LLM 回答。

同时，本项目也作为 Memory Extraction 与 Memory Lifecycle 的实验平台。

## 3. 核心用户流程

```text
用户登录
    ↓
创建 Conversation
    ↓
与 LLM 聊天
    ↓
Message 持久化
    ↓
Memory Extraction
    ↓
Memory Store
    ↓
创建新的 Conversation
    ↓
Memory Recall
    ↓
注入 LLM Context
    ↓
生成带有用户长期上下文的回答
```

## 4. MVP 范围

### 4.1 用户系统

必须支持：

- 注册
- 登录
- JWT Authentication
- 获取当前用户
- 用户数据隔离

后续可选：

- OAuth
- 找回密码
- 邮箱验证

### 4.2 Conversation 系统

用户可以：

- 创建 Conversation
- 查看自己的 Conversation 列表
- 打开 Conversation
- 修改 Conversation 标题
- 删除或归档 Conversation
- 查看历史 Message

一个 Conversation 只能属于一个 User。

### 4.3 Chat

必须支持：

- 用户发送 Message
- Assistant 调用 LLM
- Assistant Response 使用 SSE 流式返回
- User / Assistant Message 都要落库
- LLM 失败时能够明确记录失败状态

第一版不要求：

- SSE 断线续传
- Redis
- MQ
- 分布式 Worker
- Durable Execution

### 4.4 Memory Extraction

系统需要从聊天内容中识别值得长期保存的 Memory Candidate。

第一版 Memory Type：

- `profile`
- `preference`
- `goal`
- `episodic`

Candidate 示例：

```json
{
  "type": "goal",
  "subject": "career_direction",
  "content": "用户希望从事 AI 应用工程方向",
  "confidence": 0.94,
  "importance": 0.85,
  "reason": "用户表达了一个具有持续性的未来目标"
}
```

### 4.5 Memory Storage

每条 Memory 必须属于一个 User。

至少支持以下字段：

- type
- subject
- content
- structured_value
- confidence
- importance
- status
- valid_from
- valid_until
- created_at
- updated_at

第一版 Status：

- `active`
- `superseded`
- `expired`
- `deleted`

### 4.6 Memory Inspector

Web 端需要提供一个页面或侧边栏，让用户能够查看系统保存的 Memory。

至少展示：

- Memory Type
- Subject
- Content
- Confidence
- Importance
- Status
- Created At
- Updated At

后续可以增加：

- 手工修正
- 手工删除
- Pin
- Feedback
- Source Message

### 4.7 Memory Recall

用户发送新 Message 时，需要召回当前问题可能相关的 Active Memory。

v0.1 可以暂时不使用向量数据库。

初期可以综合：

- memory type
- subject
- recency
- importance
- confidence
- keyword relevance

进行简单 Ranking。

### 4.8 Memory Prompt Injection

召回后的 Memory 需要以独立 Context 区块注入 LLM。

示例：

```text
# Relevant User Memories

以下是与当前用户有关的长期记忆。
这些信息可能不完整，也可能已经过时，仅在与当前问题相关时使用。

- 用户更倾向于 AI-native 团队。
- 用户正在研究 Agent 与 RAG 工程。
```

不应该把 Memory 当成绝对事实。

## 5. v0.1 非目标

第一版暂不考虑：

- Multi-Agent
- 复杂 Tool Calling
- MCP
- Redis Cluster
- Message Queue
- 独立 Vector Database
- 自动遗忘算法
- 高级 Temporal Reasoning
- 多地域部署
- Production-grade distributed runtime

## 6. 功能验收标准

### Authentication

- 未登录用户不能访问 Conversation。
- User A 不能读取 User B 的 Conversation。
- User A 不能读取 User B 的 Memory。

### Chat

- Assistant Token 能够逐步显示。
- 页面刷新后历史 Message 仍然存在。
- LLM 调用失败不会破坏 Conversation 状态。

### Memory Extraction

当 Conversation 中存在具有长期价值的信息时，系统应生成结构化 Memory Candidate。

对于普通寒暄、临时状态等信息，应尽量避免写入 Memory。

### Memory Recall

在 Conversation A 中形成的 Memory，可以在合适情况下影响 Conversation B 中的回答。

## 7. Milestone

### M1 — Multi-user Streaming Chat

- Authentication
- Conversation
- Message
- SSE
- PostgreSQL Persistence

### M2 — Memory Extraction

- Memory Schema
- Extraction Prompt
- Extraction Trigger
- Memory Inspector

### M3 — Memory Recall

- Retrieval Strategy
- Prompt Injection
- Cross-conversation Recall

### M4 — Memory Resolution

- SAME
- UPDATE
- MERGE
- CONFLICT
- SUPERSEDE

### M5 — Evaluation

- 标注测试集
- Precision
- Recall
- Prompt / Model 对比实验

### M6 — Advanced Retrieval

- Embedding
- pgvector
- Hybrid Retrieval
- Ranking
- Temporal Decay
