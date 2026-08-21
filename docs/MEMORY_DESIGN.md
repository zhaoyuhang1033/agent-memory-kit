# Agent Memory Kit — Memory 设计文档

## 1. Memory Core 需要解决的问题

Memory Subsystem 主要回答四个问题：

1. 什么信息值得记？
2. Memory 应该如何表示？
3. 新信息出现后，旧 Memory 应该如何变化？
4. 当前请求应该召回哪些 Memory？

## 2. Memory 与 Conversation Context 的区别

不是每条 Message 都应该成为 Memory。

例如：

```text
“我今天有点累。”
```

通常属于临时 Context。

而：

```text
“我一般晚上工作效率更高。”
```

可能属于长期 Preference。

Memory Extraction 至少需要考虑：

- Persistence
- Future Utility
- Specificity
- Confidence
- Personal Relevance

## 3. 第一版 Memory Type

### Profile

相对稳定的用户事实。

例如：

```text
用户是一名软件工程师。
用户使用 Python 开发 AI Backend。
```

### Preference

用户的偏好、倾向、喜欢或不喜欢。

例如：

```text
用户更喜欢实用型开源项目。
用户更倾向 AI-native 团队。
```

### Goal

用户当前或长期目标。

例如：

```text
用户希望提升 Agent Memory 工程能力。
用户准备开发一个开源 AI 项目。
```

### Episodic

对未来有一定价值的历史事件。

例如：

```text
用户最近参加了一次 AI 工程师面试。
用户开始开发 Agent Memory Kit。
```

Episodic Memory 通常应比 Profile 的有效期更短。

## 4. MemoryCandidate Schema

```python
class MemoryCandidate(BaseModel):
    type: Literal[
        "profile",
        "preference",
        "goal",
        "episodic",
    ]

    subject: str
    content: str

    confidence: float
    importance: float

    reason: str | None = None
```

后续可能加入：

```text
source_message_ids
evidence
valid_from
valid_until
metadata
```

M2 已为持久化后的 Memory 增加 Provenance：

```text
source_conversation_id
extraction_job_id
source_message_ids
reason
```

`source_message_ids` 当前记录本次固定提取窗口的完整消息范围，便于审计和重放，不宣称每条
消息都是该 Memory 的直接证据。后续可以让 Extractor 输出精确 Evidence IDs，并由应用代码
校验这些 ID 必须属于当前输入窗口。

## 5. Memory Extraction 原则

Extractor 应优先保证 Precision，而不是尽可能多地存信息。

安全边界：

- 只提取用户明确表达或确认的信息；
- 不根据 Assistant 的陈述推断用户事实；
- 不推断健康、族裔、宗教、政治或性取向等敏感属性；
- 不保存密码、API Key、Token、金融账号等秘密；
- 每次最多返回 5 条 Candidate，宁缺毋滥。

好的 Memory：

```text
用户准备长期学习 Python 与 Agent Engineering。
```

不好的 Memory：

```text
用户今天喝了咖啡。
```

除非上下文明确表达：

```text
用户长期每天早上都会喝咖啡。
```

### 推荐判断维度

```text
Persistence      是否长期有效
Future Utility   未来是否可能帮助回答
Specificity      是否足够明确
Confidence       是否能确定用户确实表达了该信息
```

概念上可以理解为：

```text
memory_score =
    persistence
  + usefulness
  + specificity
  + confidence
```

v0.1 不要求真的实现数学公式。

## 6. Extraction Trigger

不建议每一句 Message 都触发 LLM Extraction。

### v0.1

Assistant Response 完成后，对最近一段 Conversation Window 执行 Extraction。

### 后续

可以增加：

- Conversation End
- Message Count Threshold
- Context Token Threshold
- 发现显式 Memory Signal
- 用户明确说“记住这个”

## 7. Memory Lifecycle

```text
Candidate
   ↓
Create
   ↓
Active
   ↓
Update / Merge / Supersede
   ↓
Expired / Superseded / Deleted
```

## 8. Memory Relation

### NEW

不存在语义相同的旧 Memory。

Action：

```text
CREATE
```

### SAME

与旧 Memory 基本一致，没有新增价值。

Action：

```text
IGNORE
```

### SUPPLEMENT

与旧 Memory 一致，但增加了新的信息。

例如：

```text
Old:
用户喜欢 Python。

New:
用户主要使用 Python 开发 AI 应用。
```

Action：

```text
MERGE
```

### UPDATE

同一 Subject 出现新的状态。

例如：

```text
Old:
用户正在学习 TypeScript。

New:
用户现在主要学习 Python。
```

Action：

```text
UPDATE
```

### CONFLICT

新信息与 Active Memory 冲突，但暂时无法确定哪一条应该取代另一条。

可以：

```text
REVIEW
```

或者交给 Resolver LLM 进一步判断。

### SUPERSEDE

新状态明确取代旧状态。

例如：

```text
Old:
用户正在找工作。

New:
用户已经入职。
```

Action：

```text
SUPERSEDE
```

## 9. Memory Action

统一 Action：

```text
CREATE
UPDATE
MERGE
SUPERSEDE
IGNORE
DELETE
```

LLM 可以输出推荐 Action。

真正执行数据库操作的必须是 Application Code。

## 10. Temporal Validity

Memory 不一定永久为真。

因此需要：

```text
valid_from
valid_until
```

例如：

```text
2026-01:
用户正在寻找 AI Engineering 工作。

2026-09:
用户已经开始新工作。
```

第一条 Memory 并不是错误，而是已经成为历史状态。

## 11. Storage 原则

Memory 更新时不要直接覆盖导致历史丢失。

推荐：

```text
旧 Memory → superseded
新 Memory → active
```

这样可以支持：

- Temporal Reasoning
- Debug
- Evaluation
- Audit
- Memory Replay

## 12. Recall

v0.1 可以使用简单 Ranking。

概念：

```text
score =
    relevance
  + importance
  + confidence
  + recency
  + type relevance
```

后续升级：

```text
semantic similarity
+
keyword relevance
+
importance
+
recency
+
temporal validity
```

## 13. Prompt Injection

建议：

```text
# Relevant User Memories

下面是系统保存的用户长期记忆。
这些信息可能不完整或已经过时。
仅在与当前问题相关时使用，不要强行引用。

- ...
- ...
```

不要让 LLM 把 Memory 当作不可质疑的 Ground Truth。

## 14. Memory Inspector

Memory Inspector 不只是产品功能，也是核心 Debug Tool。

至少展示：

```text
Type
Subject
Content
Confidence
Importance
Status
Created At
Updated At
```

后续增加：

```text
Source Messages
Previous Versions
Resolver Action
Reason
```

## 15. Evaluation

建立人工标注 Benchmark。

每个 Case：

```text
conversation
expected memories
expected ignored information
```

主要指标：

### Precision

系统提取出来的 Memory 中，有多少确实值得长期保存。

### Recall

人工认为应该保存的 Memory 中，有多少被成功提取。

项目早期应优先保证 Precision，避免 Memory Pollution。
