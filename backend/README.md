# Agent Memory Kit 后端开发指南

这份文档既是后端的运行手册，也用于解释本项目使用的 Python Web 开发生态。

## 一、技术组件及其职责

### Python 虚拟环境（venv）

虚拟环境为当前项目创建一套独立的 Python 运行环境和依赖目录，避免不同项目之间的
依赖版本互相影响。

本项目的虚拟环境位于：

```text
backend/.venv
```

它已被 `.gitignore` 忽略，不应提交到 Git。

### uv 与 pip

`pip` 是 Python 标准的软件包安装工具。`uv` 是速度更快、功能更完整的 Python
项目与依赖管理工具。

本项目推荐使用 `uv`；如果本机尚未安装 `uv`，也可以先使用 `pip` 完成开发环境搭建。

依赖统一声明在：

```text
backend/pyproject.toml
```

`pyproject.toml` 类似 Node.js 项目中的 `package.json`，用于描述：

- 项目名称和版本；
- 支持的 Python 版本；
- 运行依赖；
- 开发与测试依赖；
- pytest、Ruff、mypy 等工具的配置。

### FastAPI

FastAPI 是本项目的 HTTP API 框架，负责：

- 路由；
- 请求参数解析；
- Pydantic 数据校验；
- 依赖注入；
- OpenAPI 文档生成；
- 后续的 SSE 流式响应。

### Uvicorn

FastAPI 描述的是应用本身，Uvicorn 才是实际监听端口、接收 HTTP 请求的 ASGI
服务器。

可以简单理解为：

```text
浏览器
  → Uvicorn（HTTP / ASGI Server）
  → FastAPI（路由与应用逻辑）
  → Service / Database
```

### Pydantic Settings

Pydantic Settings 将环境变量解析成强类型 Python 配置对象。

例如：

```text
DATABASE_URL
DEBUG
API_V1_PREFIX
```

应用代码不应在各个模块中随意读取环境变量，而应统一通过
`app/core/config.py` 获取配置。

### SQLAlchemy 与 asyncpg

SQLAlchemy 是 Python 的数据库工具和 ORM。本项目使用 SQLAlchemy 2.x 的异步接口。

`asyncpg` 是 SQLAlchemy 连接 PostgreSQL 时使用的异步数据库驱动：

```text
应用代码
  → SQLAlchemy AsyncSession
  → asyncpg
  → PostgreSQL
```

### Alembic

Alembic 管理数据库结构的版本变化。例如未来增加 `users` 表时，不直接手动修改线上
数据库，而是创建一份可追踪、可重复执行的 Migration。

```text
ORM Model 发生变化
  → 创建 Alembic Migration
  → 检查 Migration 内容
  → 执行 upgrade
  → PostgreSQL Schema 更新
```

M1B 已创建第一份 Migration：`20260819_0001_create_users.py`。它负责创建使用 UUID 主键、
唯一 email 约束和 UTC 时间字段的 `users` 表。

### pytest

pytest 是 Python 测试框架。本项目把测试分为：

- 默认测试：不依赖外部数据库，适合快速执行；
- Integration Test：连接真实 PostgreSQL，验证系统集成行为。

### Ruff

Ruff 是 Python 代码检查工具，负责发现：

- 未使用的导入；
- 错误或不规范的导入顺序；
- 常见 Python 编码问题；
- 不符合项目规范的代码。

### mypy

mypy 对 Python Type Hints 进行静态检查。

Python 在运行时仍然是动态类型语言，但 mypy 可以在代码运行前发现部分类型错误，
这对维护 Service、Schema 和数据库边界很有帮助。

## 二、环境要求

- Python 3.12+
- PostgreSQL 16+
- 推荐安装 `uv`

下面的命令针对 Windows 上的 Git Bash。Git Bash 提供 Bash 命令和 Unix 风格路径，
但实际运行的仍然是 Windows Python：

```text
Git Bash（Shell）
  → Windows python.exe
  → Windows Virtual Environment
  → FastAPI
```

因此 Git Bash 虚拟环境的激活文件是 `.venv/Scripts/activate`；真正的 Linux 或 WSL
环境则是 `.venv/bin/activate`。

## 三、第一次搭建开发环境

从仓库根目录开始执行。

### 1. 进入后端目录

```bash
cd backend
```

后面的命令默认都在 `backend` 目录执行。

### 2. 检查 Git Bash 能否找到 Python

```bash
command -v python
python --version
```

项目要求 Python 3.12 或更高版本。

如果第一条命令没有输出，说明 Python 可能已经安装，但其目录没有加入 Git Bash 的
`PATH`。可以尝试从 Windows 的用户级 Python 目录中查找：

```bash
local_app_data="$(cygpath -u "$LOCALAPPDATA")"
find "$local_app_data/Python" -maxdepth 2 -iname python.exe 2>/dev/null
unset local_app_data
```

如果输出了多个解释器，优先选择 Python 3.12 或更新的稳定版本。将实际输出路径临时加入
当前 Git Bash 的 `PATH`，例如：

```bash
export PATH="/c/Users/你的用户名/AppData/Local/Python/pythoncore-3.14-64:$PATH"
```

上面的目录只是示例，必须替换成 `find` 实际找到的目录，然后再次检查：

```bash
command -v python
python --version
```

如果直接执行 Python 仍然提示 `Access is denied`，说明是 Windows Python 本身的安装或
权限问题，需要先修复或重新安装 Python；重新创建虚拟环境无法绕过一个不能执行的基础
解释器。

### 3. 重建虚拟环境

虚拟环境会记录创建它的基础 Python 绝对路径，不能在不同 Python 安装之间直接搬用。

如果当前已有一个不能运行的 `.venv`，先把它改名保留，以便必要时排查：

```bash
if [[ -d .venv ]]; then
  mv .venv ".venv.backup-$(date +%Y%m%d-%H%M%S)"
fi
```

然后使用 Git Bash 当前能够执行的 Python 创建新环境：

```bash
python -m venv .venv
```

确认环境文件已经生成：

```bash
test -f .venv/Scripts/activate && echo "虚拟环境创建成功"
```

### 4. 激活虚拟环境

激活虚拟环境：

```bash
source .venv/Scripts/activate
```

激活以后，当前终端中的 `python` 和 `pip` 默认指向 `.venv`。

检查当前使用的解释器：

```bash
command -v python
python --version
python -c "import sys; print(sys.executable); print(sys.prefix)"
```

输出路径应该位于当前项目的 `backend/.venv` 中。如果仍然指向系统 Python，说明虚拟
环境没有成功激活。

### 5. 安装依赖

推荐使用 uv：

```bash
uv sync --dev
```

`sync` 会根据 `pyproject.toml` 同步项目环境；`--dev` 表示同时安装测试和代码质量
工具。

如果暂时没有安装 uv，可以使用 pip：

```bash
python -m pip install -e .
python -m pip install pytest pytest-asyncio httpx ruff "mypy>=1.17,<2"
```

这里使用 `python -m pip` 而不是直接调用 `pip`，是为了明确保证依赖安装到指定的
Python 虚拟环境中。

`-e .` 表示以 Editable Mode 安装当前项目。修改 `app/` 中的源码后，不需要重新
安装项目包。

## 四、加载数据库连接配置

本地连接信息保存在：

```text
docs/connection_info.txt
```

该文件已被 Git 忽略，不能提交到仓库。

在 `backend` 目录执行下面的 Git Bash 命令：

```bash
connection_file="../docs/connection_info.txt"

if [[ ! -f "$connection_file" ]]; then
  echo "找不到 $connection_file" >&2
  return 1 2>/dev/null || exit 1
fi

database_url_line="$(grep -m 1 -E '^[[:space:]]*DATABASE_URL[[:space:]]*=' "$connection_file")"

if [[ -z "$database_url_line" ]]; then
  echo "docs/connection_info.txt 中缺少 DATABASE_URL" >&2
  return 1 2>/dev/null || exit 1
fi

database_url="${database_url_line#*=}"
database_url="$(printf '%s' "$database_url" | sed -e "s/^[[:space:]\"']*//" -e "s/[[:space:]\"']*$//")"
database_url="${database_url/#postgresql:\/\//postgresql+asyncpg://}"
export DATABASE_URL="$database_url"
unset database_url database_url_line connection_file
```

这段命令会：

1. 找到 `DATABASE_URL`；
2. 取出等号右边的连接串；
3. 使用 `export` 写入当前 Git Bash 进程的环境变量；
4. 在必要时切换为 SQLAlchemy 的 asyncpg URL 格式。

连接串不会被打印，也不会生成 `.env` 文件。

只检查变量是否成功加载，不显示凭据：

```bash
if [[ -n "${DATABASE_URL:-}" ]]; then
  echo "DATABASE_URL 已加载"
else
  echo "DATABASE_URL 未加载"
fi
```

环境变量只在当前 Git Bash 终端及其子进程中生效。重新打开终端后需要再次加载。

### 配置 JWT Secret

Authentication API 要求提供至少 32 个字符的 `JWT_SECRET`。首次配置时可以复制示例文件：

```bash
cp .env.example .env
```

然后使用 Git Bash 生成随机 Secret：

```bash
openssl rand -hex 32
```

把输出写入本地 `.env` 的 `JWT_SECRET`。不要提交 `.env`，也不要在日志、截图或聊天中
粘贴真实 Secret。测试代码会使用独立的固定测试 Secret，不依赖开发环境 Secret。

## 五、验证 PostgreSQL 连接

确保已经执行上一节的连接配置，然后运行：

```bash
python -m pytest -m integration -p no:cacheprovider
```

参数含义：

- `-m integration`：只运行标记为 Integration 的测试；
- `-p no:cacheprovider`：不创建 pytest 缓存目录。

期望结果：

```text
8 passed
```

数据库集成测试包括基础连接检查：

```sql
SELECT 1
```

以及 Authentication、Conversation CRUD、Message History、Cursor Pagination、跨用户隔离
和数据库零 Foreign Key 验证。集成测试运行在外层事务中，测试结束后回滚创建的业务数据。

## 六、启动 FastAPI

确保当前位于 `backend` 目录，然后执行：

```bash
python -m uvicorn app.main:app --reload
```

`app.main:app` 的含义是：

```text
app.main  → Python 模块 app/main.py
app       → 该模块中的 FastAPI 应用对象
```

`--reload` 会监控源码变化，并在开发过程中自动重启服务。该参数适合本地开发，不用于
生产环境。

正常启动后，默认监听：

```text
http://127.0.0.1:8000
```

## 七、手动验证 HTTP API

保持服务终端继续运行，打开第二个 Git Bash 终端：

```bash
curl http://127.0.0.1:8000/health
```

期望响应：

```json
{"status":"ok"}
```

`/health` 是 Liveness Endpoint，只表示 HTTP 进程能够正常响应。它故意不访问
PostgreSQL，因此数据库临时不可用时，仍然可以区分“Web 进程故障”和“数据库故障”。

FastAPI 自动生成的 Swagger API 文档：

```text
http://127.0.0.1:8000/docs
```

M1B Authentication API：

```text
POST /api/v1/auth/register
POST /api/v1/auth/login
GET  /api/v1/auth/me
```

Register 和 Login 使用 JSON Request Body。`/auth/me` 使用：

```text
Authorization: Bearer <access_token>
```

Access Token 默认有效期为 30 分钟。第一版不提供 Refresh Token、Logout、OAuth 或邮箱验证。

M1C Conversation API：

```text
POST   /api/v1/conversations
GET    /api/v1/conversations
GET    /api/v1/conversations/{conversation_id}
PATCH  /api/v1/conversations/{conversation_id}
DELETE /api/v1/conversations/{conversation_id}
GET    /api/v1/conversations/{conversation_id}/messages
```

Conversation List 和 Message History 使用不透明 Cursor Pagination。所有资源查询强制当前
User Scope；不存在与跨用户访问统一返回 `conversation_not_found`。

验证结束后，在运行 Uvicorn 的终端按 `Ctrl+C` 停止服务。

### 启动 M2 Memory Worker

Memory 提取与 HTTP/SSE 进程解耦。另开一个终端并保持相同环境变量，然后运行：

```bash
python -m app.services.memory.worker
```

Assistant 回复落库后会为对应 Conversation 合并一个延迟任务。Worker 从 PostgreSQL 租约
到期任务、固定本次消息高水位，并在结构化输出通过 Pydantic 校验后写入 Memory。

Memory Inspector API：

```text
GET    /api/v1/memories
DELETE /api/v1/memories/{memory_id}
```

## 八、运行自动化测试

运行默认测试：

```bash
python -m pytest -p no:cacheprovider
```

期望结果：

```text
24 passed, 8 deselected
```

这里的 `8 deselected` 是数据库集成测试。默认测试主动排除它，从而保证日常测试快速且
不会意外访问外部数据库。

显式运行数据库集成测试：

```bash
python -m pytest -m integration -p no:cacheprovider
```

运行全部测试时，可以显式覆盖默认的 Marker 过滤条件：

```bash
python -m pytest -m "" -p no:cacheprovider
```

## 九、运行代码质量检查

### Ruff

```bash
python -m ruff check . --no-cache
```

期望结果：

```text
All checks passed!
```

### mypy

```bash
python -m mypy app tests --no-incremental
```

期望结果：

```text
Success: no issues found
```

## 十、验证 Alembic 配置

查看当前 Migration Head：

```bash
python -m alembic heads
```

M1C 当前 Migration Head，期望输出：

```text
20260819_0002 (head)
```

常用命令包括：

```bash
# 把数据库升级到最新版本
python -m alembic upgrade head

# 根据 ORM Metadata 生成一份候选 Migration
python -m alembic revision --autogenerate -m "add users table"

# 回退一份 Migration
python -m alembic downgrade -1
```

自动生成的 Migration 必须人工检查后再执行，不能默认认为生成结果完全正确。

## 十一、清理当前终端中的数据库凭据

完成验证后，可以删除当前 Git Bash 进程中的连接变量：

```bash
unset DATABASE_URL
```

这不会删除 `docs/connection_info.txt`，只会清理当前终端的环境变量。

## 十二、常用命令速查

以下命令都在 `backend` 目录执行：

```bash
# 启动开发服务器
python -m uvicorn app.main:app --reload

# 默认测试
python -m pytest -p no:cacheprovider

# 数据库集成测试
python -m pytest -m integration -p no:cacheprovider

# 代码规范检查
python -m ruff check . --no-cache

# 静态类型检查
python -m mypy app tests --no-incremental

# 查看 Migration Head
python -m alembic heads
```
