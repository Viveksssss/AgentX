# AgentX

> **项目概述**: 一个基于 FastAPI + PostgreSQL + Elasticsearch + Redis 的金融 RAG（检索增强生成）智能问答系统。用户上传文档 → 文档解析+向量化存入ES → 用户提问 → 混合检索（关键词+向量）召回相关段落 → LLM 基于召回内容生成回答并流式返回。

---

## 第一阶段：基础设施搭建（地基）

### 1.1 项目骨架初始化

- [ ] **创建 FastAPI 项目目录结构**
  - `app/` 主应用目录
  - `app/router/` 路由层
  - `app/service/` 业务逻辑层
  - `app/models/` 数据库模型层
  - `app/schemas/` Pydantic 请求/响应模型
  - `app/utils/` 工具函数
  - `app/exceptions/` 自定义异常

- [ ] **编写 `app_main.py` 入口文件**
  - 创建 `FastAPI()` 实例
  - 添加 `CORSMiddleware` 中间件（允许跨域）
  - 通过 `app.include_router()` 注册路由模块
  - 使用 `uvicorn.run()` 启动服务

- [ ] **配置环境变量管理**
  - 创建 `.env` 文件和 `.env.example`
  - 使用 `python-dotenv` 的 `load_dotenv()` 加载
  - 关键变量：`DATABASE_URL`, `ES_HOST`, `REDIS_HOST`, `DASHSCOPE_API_KEY`, `JWT_SECRET_KEY`

- [ ] **搭建 Docker 开发环境**
  - 编写 `docker-compose.yml`：定义 FastAPI、PostgreSQL、Elasticsearch、Redis 四个容器
  - PostgreSQL: 挂载 `init.sql` 自动建表
  - 配置容器间网络 `gsk_network`
  - 编写 `Dockerfile`：基于 Python 镜像，安装依赖，启动 uvicorn

### 1.2 数据库设计与初始化

- [ ] **设计 PostgreSQL 数据库表结构**（编写 `init.sql`）
  - `users` 表：`id`, `username`, `password_hash`, `created_at`, `updated_at`
  - `sessions` 表：`session_id`(16位), `session_name`, `user_id`, `created_at`, `updated_at`
  - `messages` 表：`message_id`(UUID), `session_id`, `user_question`, `model_answer`, `documents`, `recommended_questions`, `think`, `created_at`
  - `knowledgebases` 表：`id`, `user_id`, `file_name`, `created_at`, `updated_at`
  - `document_uploads` 表：记录每次文档上传的元信息
  - 为高频查询字段创建索引（`user_id`, `session_id`, `created_at`）

- [ ] **配置 SQLAlchemy ORM**
  - `utils/database.py`：创建 `engine` 和 `SessionLocal`
  - 实现 `get_db()` 生成器函数（FastAPI 依赖注入用）
  - `models/base.py`：创建 `Base = declarative_base()`

- [ ] **编写 SQLAlchemy 模型类**
  - `models/user.py`：`User` 模型
  - `models/session.py`：`Session` 模型
  - `models/message.py`：`Message` 和 `KnowledgeBase` 模型
  - `models/document_upload.py`：`DocumentUpload` 模型
  - 每个模型映射到对应的数据库表

---

## 第二阶段：用户认证系统

### 2.1 密码安全

- [ ] **实现密码哈希与验证**（`utils/password.py`）
  - 使用 `bcrypt` 库
  - `hash_password(password)` → 对明文密码进行哈希
  - `verify_password(plain, hashed)` → 验证明文与哈希是否匹配

### 2.2 JWT 令牌管理

- [ ] **配置 JWT**（`service/auth.py`）
  - 使用 `fastapi_jwt` 库的 `JwtAccessBearerCookie`
  - 配置 `secret_key`、令牌有效期（2天）
  - 实现 `create_token(user_id, username)` 生成 JWT
  - subject 中包含 `user_id`, `user_name`, `salting`(随机盐)

### 2.3 认证接口

- [ ] **实现注册接口** `POST /register`
  - `router/user_rt.py`
  - 检查用户名是否已存在
  - 对密码进行 bcrypt 哈希
  - 写入 `users` 表
  - 返回成功消息

- [ ] **实现登录接口** `POST /login`
  - 接收 `username` + `password`
  - 查询数据库验证用户
  - 验证密码哈希
  - 返回 `access_token`（Bearer 格式）

- [ ] **实现认证依赖注入**
  - 使用 `JwtAuthorizationCredentials = Security(access_security)` 保护接口
  - 从 token 中提取 `user_id`，未认证返回 401

- [ ] **自定义异常处理**
  - `exceptions/auth.py`：定义 `AuthError` 自定义异常
  - 在登录/注册失败时抛出

---

## 第三阶段：RAG 核心引擎

### 3.1 Elasticsearch 连接与基础操作

- [ ] **封装 ES 连接**（`service/core/rag/utils/es_conn.py`）
  - 创建 `ESConnection` 单例类（使用 `@singleton` 装饰器）
  - 初始化 Elasticsearch 客户端（basic_auth）
  - 加载索引 mapping 配置

- [ ] **实现 ES 数据插入** `insert()`
  - 接收文档列表，使用 `bulk` API 批量插入
  - 包含重试机制（默认2次）
  - 超时处理

- [ ] **实现 ES 数据检索** `search()`
  - 构建 Bool Query（filter 条件 + must 匹配）
  - 支持全文检索（MatchTextExpr）+ 向量检索（MatchDenseExpr）+ 融合（FusionExpr）
  - 支持高亮、排序、聚合、分页
  - 支持 knn 向量搜索

- [ ] **实现 ES 数据删除** `delete()`
  - `delete_by_query` API
  - 支持按条件（term/wildcard）删除

### 3.2 文档解析与分块（Chunking）

- [ ] **实现文档格式解析器**
  - `service/core/deepdoc/parser/pdf_parser.py`：PDF 解析（含 OCR、表格提取）
  - `service/core/deepdoc/parser/docx_parser.py`：DOCX 解析
  - `service/core/deepdoc/parser/excel_parser.py`：Excel 解析
  - `service/core/deepdoc/parser/txt_parser.py`：TXT 解析
  - `service/core/deepdoc/parser/html_parser.py`：HTML 解析
  - `service/core/deepdoc/parser/markdown_parser.py`：Markdown 解析
  - `service/core/deepdoc/parser/json_parser.py`：JSON 解析

- [ ] **实现统一入口函数** `chunk()`（`service/core/rag/app/naive.py`）
  - 根据文件扩展名分发到对应解析器
  - 调用解析器获得 `sections`（文本段落）+ `tables`（表格）
  - 使用 `naive_merge()` 按 delimiter 和 token 数合并段落为 chunks
  - 使用 `tokenize_chunks()` 对每个 chunk 进行分词处理

- [ ] **实现中文分词器**（`service/core/rag/nlp/rag_tokenizer.py`）
  - 基础分词 `tokenize()`
  - 细粒度分词 `fine_grained_tokenize()`

### 3.3 文本向量化（Embedding）

- [ ] **实现 Embedding 生成**（`service/core/rag/nlp/model.py`）
  - 调用阿里云 DashScope API（OpenAI 兼容接口）
  - 使用 `text-embedding-v3` 模型，1024 维
  - 支持单文本和批量文本的向量生成
  - 实现重排序 `rerank_similarity()`

### 3.4 文档入库流水线

- [ ] **实现 `file_parse.py` 完整流水线**
  - `parse(file_path)` → 调用 `chunk()` 解析文档为 chunks
  - `batch_generate_embeddings(texts)` → 批量生成向量
  - `process_items(items, file_name, index_name)` → 为每个 chunk 组装 ES 文档格式
    - 生成 `chunk_id`（xxhash）
    - 构建包含 `content_ltks`, `content_with_weight`, `q_1024_vec` 等字段的字典
  - `execute_insert_process(file_path, file_name, index_name)` → 编排完整流程
    - parse → process_items → ESConnection.insert()

### 3.5 混合检索（Hybrid Search）

- [ ] **实现全文检索查询构建**（`service/core/rag/nlp/query.py`）
  - `question()` 方法：分析用户问题，生成关键词匹配表达式
  - 设置 `minimum_should_match` 参数
  - `hybrid_similarity()` 方法：计算关键词相似度 + 向量相似度的加权融合

- [ ] **实现 Dealer 检索调度器**（`service/core/rag/nlp/search_v2.py`）
  - `search()` → 构建查询请求，执行 ES 搜索
  - `retrieval()` → 完整的检索流程：
    1. 调用 `search()` 获取候选结果
    2. 调用 `rerank_by_model()` 或 `rerank()` 对结果重排序
    3. 按 `vector_similarity_weight` 融合关键词分数和向量分数
    4. 组装返回格式（chunks + doc_aggs）
  - `rerank()` → 基于关键词+向量的重排序
  - `rerank_by_model()` → 使用重排序模型的重排序
  - `insert_citations()` → 在回答中插入引用标注

- [ ] **实现 `retrieval.py` 对外检索接口**
  - 创建 ESConnection 和 Dealer 全局实例
  - `retrieve_content(indexNames, question)` → 调用 dealer.retrieval()
  - 提取并格式化结果（chunk_id, document_name, content, similarity）

### 3.6 备选检索方案

- [ ] **实现 `retrieval2.py` 直接 ES 检索**
  - 手动构建混合检索的 ES DSL 查询
  - 使用 `script_score` 融合：`cosineSimilarity + _score`
  - 使用 jieba 分词构建 terms 查询
  - 设置相似度阈值过滤低质量结果

---

## 第四阶段：对话与 LLM 集成

### 4.1 LLM 客户端封装

- [ ] **配置 OpenAI 兼容客户端**
  - `openai.OpenAI(api_key=..., base_url=...)`
  - 使用阿里云 DashScope 作为 LLM 后端
  - 对话模型：`deepseek-r1`（支持流式 + reasoning_content）
  - 推荐问题生成模型：`qwen2.5-7b-instruct`

### 4.2 流式对话引擎

- [ ] **实现 `get_chat_completion()` 核心函数**（`service/core/chat.py`）
  - **输入**：`session_id`, `question`, `retrieved_content`, `user_id`
  - **步骤1**：从 Redis 获取快速解析的文档内容
  - **步骤2**：构建 system prompt，包含：
    - 知识库检索内容（编号引用）
    - 当前会话文档内容
  - **步骤3**：调用 LLM streaming API
  - **步骤4**：流式输出，发送 SSE 事件：
    - `event: message` → 包含 `{"role":"assistant", "content":"...", "thinking": false}`
    - 当有 `reasoning_content` 时 → `thinking: true`
    - `finish_reason == "stop"` 时：
      - 生成推荐问题（3个）
      - 发送 `event: end` + `[DONE]`
      - 写入 messages 表
      - 更新/创建 session 名称
  - **步骤5**：错误处理，发送 `event: error`

- [ ] **实现推荐问题生成** `generate_recommended_questions()`
  - 根据用户问题 + 文档上下文
  - 调用 `qwen2.5-7b-instruct`，`response_format={"type": "json_object"}`
  - 返回 3 个相关推荐问题
  - 包含 JSON 解析容错（正则清理 markdown 代码块）

- [ ] **实现会话名称生成** `generate_session_name()`
  - 根据用户第一个问题自动生成简洁的会话标题
  - 调用 LLM 返回 `{"session_name": "..."}`

### 4.3 对话数据持久化

- [ ] **实现 `write_chat_to_db()`**
  - 将 `session_id`, `user_question`, `model_answer`, `documents`(JSON), `recommended_questions`, `think` 写入 `messages` 表
  - 使用原生 SQL（`text()`）执行 INSERT

- [ ] **实现 `update_session_name()`**
  - 检查 `sessions` 表是否已有该 session_id
  - 不存在则生成 `session_name` 并 INSERT

---

## 第五阶段：API 接口层

### 5.1 对话相关接口（`router/chat_rt.py`）

- [ ] **`POST /create_session`** — 创建新会话
  - JWT 认证
  - 生成 16 位随机 session_id（UUID4 去横线取前16位）
  - 返回 `SessionResponse`

- [ ] **`POST /quick_parse`** — 快速文档解析
  - 接收 `session_id` + `file`（UploadFile）
  - 限制：每个 session 一个文档
  - 支持 PDF(≤4页)、DOCX(≤4000字符)、TXT(≤4000字符)
  - 解析结果存入 Redis（2小时过期）
  - 同时记录到 `document_uploads` 表

- [ ] **`GET /get_parsed_content`** — 获取已解析内容
  - 从 Redis 读取当前 session 的文档内容

- [ ] **`POST /chat_on_docs`** — 核心对话接口
  - JWT 认证
  - 接收 `session_id` + `{"message": "..."}`
  - 调用 `retrieve_content()` 检索相关文档
  - 返回 `StreamingResponse`（SSE 格式）

- [ ] **`POST /upload_files`** — 知识库文件上传
  - JWT 认证
  - 批量上传文件到 `storage/file/{session_id}/`
  - 验证 Excel 文件格式
  - 检查文件名重复（查 `knowledgebases` 表）
  - 调用 `execute_insert_process()` 解析+入库 ES
  - 调用 `insert_knowledgebase()` 记录到 PostgreSQL

- [ ] **`GET /sessions/{session_id}/documents`** — 查询会话文档
  - 返回该会话的所有文档上传记录

- [ ] **`GET /sessions/{session_id}/documents/summary`** — 文档摘要
  - 返回最新文档名、类型、上传时间、总数

### 5.2 历史记录接口（`router/history_rt.py`）

- [ ] **`GET /get_files`** — 获取用户知识库文档列表
  - JWT 认证
  - 查询 `knowledgebases` 表按 `user_id`

- [ ] **`DELETE /delete_file/{file_name}`** — 删除文档
  - URL 解码文件名
  - 从 PostgreSQL 删除记录
  - 从 Elasticsearch 删除数据（`delete_by_query`）
  - 删除本地文件

- [ ] **`GET /get_messages`** — 获取会话消息历史
  - 按 `session_id` 查询所有对话记录

- [ ] **`GET /get_sessions`** — 获取用户会话列表
  - 按 `user_id` 查询所有会话

### 5.3 用户接口（`router/user_rt.py`）

- [ ] **`POST /login`** — 登录
- [ ] **`POST /register`** — 注册
- [ ] **`POST /sts-token`** — 获取 ByteDance 语音 STS Token（附加功能）

---

## 第六阶段：数据模型与 Schema

### 6.1 Pydantic Schema 定义（`schemas/`）

- [ ] **`schemas/chat.py`**
  - `SessionResponse`：session_id, status, message
  - `ChatRequest`：message
  - `ExploreRequest/Response`：文档探索
  - `AddDocsRequest/Response`：添加文档

- [ ] **`schemas/message.py`**
  - `FilestResponse`：知识库文件列表项
  - `SessionListResponse`：会话列表
  - `SessionResponse`：单个会话信息

- [ ] **`schemas/document_upload.py`**
  - `DocumentUploadResponse`：文档上传记录
  - `SessionDocumentsResponse`：会话文档列表
  - `SessionDocumentSummary`：文档摘要

### 6.2 服务层封装（`service/`）

- [ ] **`service/quick_parse_service.py`**
  - `QuickParseService` 类
  - 封装文档格式验证、解析、Redis 存取逻辑

- [ ] **`service/document_upload_service.py`**
  - `DocumentUploadService` 类
  - CRUD 操作：创建记录、按 session 查询、检查是否存在

- [ ] **`service/document_operations.py`**
  - `delete_document()` 函数
  - 协调 PG 删除 + ES 删除 + 本地文件删除

- [ ] **`service/session_service.py`**
  - `SessionService` 类
  - 创建会话记录

---

## 第七阶段：工具与日志

### 7.1 日志系统

- [ ] **实现彩色日志**（`utils/get_logger.py`）
  - 使用 `colorlog` 库
  - 按级别显示不同颜色
  - 从环境变量读取 `LOG_LEVEL`

### 7.2 通用工具

- [ ] **文件工具**（`service/core/api/utils/file_utils.py`）
  - `get_project_base_directory()` → 获取项目根目录

- [ ] **单例装饰器**（`service/core/rag/utils/__init__.py`）
  - `@singleton` 装饰器实现

- [ ] **文档存储抽象**（`service/core/rag/utils/doc_store_conn.py`）
  - `DocStoreConnection` 抽象类
  - `MatchExpr`, `MatchTextExpr`, `MatchDenseExpr`, `FusionExpr`, `OrderByExpr` 数据类

---

## 第八阶段：整合测试与调试

- [ ] **端到端测试流程**
  - 注册用户 → 登录获取 Token
  - 创建会话 → 上传文档（PDF/DOCX/TXT）
  - 提问 → 验证流式返回 + 引用标注
  - 查看历史消息 → 查看会话列表
  - 删除文档 → 验证 ES 和 PG 同步删除

- [ ] **关键调试点检查**
  - ES 连接是否正常（检查索引 mapping）
  - 向量维度是否匹配（1024 维 `q_1024_vec`）
  - Redis 连接与过期策略
  - JWT Token 解析与过期
  - SSE 流式传输格式是否正确

---

## 架构全景图

```
┌─────────────────────────────────────────────────────┐
│                   FastAPI 应用层                      │
│  app_main.py (CORS, Router注册)                       │
├─────────────────────────────────────────────────────┤
│  路由层 (router/)                                     │
│  ├── chat_rt.py    /create_session, /chat_on_docs,   │
│  │                 /upload_files, /quick_parse       │
│  ├── history_rt.py /get_files, /get_sessions,        │
│  │                 /get_messages, /delete_file       │
│  └── user_rt.py    /login, /register, /sts-token     │
├─────────────────────────────────────────────────────┤
│  认证层 (service/auth.py)                             │
│  JWT (fastapi_jwt) + bcrypt 密码哈希                    │
├─────────────────────────────────────────────────────┤
│  服务层 (service/)                                    │
│  ├── core/chat.py         LLM 对话 + 流式输出          │
│  ├── core/retrieval.py    混合检索入口                  │
│  ├── core/file_parse.py   文档解析→ES入库流水线         │
│  ├── quick_parse_service  Redis快速文档解析             │
│  └── document_operations  文档删除服务                  │
├─────────────────────────────────────────────────────┤
│  RAG 核心引擎 (service/core/rag/)                      │
│  ├── nlp/search_v2.py     Dealer 检索调度器             │
│  ├── nlp/query.py         全文检索查询构建               │
│  ├── nlp/model.py         Embedding 生成               │
│  ├── nlp/rag_tokenizer.py 中文分词                     │
│  ├── utils/es_conn.py     ES 连接封装                  │
│  └── app/naive.py         文档 chunk 入口               │
├─────────────────────────────────────────────────────┤
│  数据层                                                │
│  ├── models/      SQLAlchemy ORM 模型                  │
│  ├── schemas/     Pydantic 请求/响应模型                │
│  └── utils/database.py   DB 连接管理                   │
├─────────────────────────────────────────────────────┤
│  基础设施 (docker-compose.yml)                         │
│  PostgreSQL ─── Elasticsearch ─── Redis ─── FastAPI    │
└─────────────────────────────────────────────────────┘
```

## 数据流图（核心链路）

```
用户上传文档
    │
    ▼
upload_files API
    │
    ├── 保存文件到 storage/file/{session_id}/
    ├── execute_insert_process()
    │   ├── chunk()         → 文档 → chunks（解析+分词）
    │   ├── generate_embedding() → chunks → 向量
    │   ├── process_items() → 组装 ES 文档（含向量）
    │   └── ESConnection.insert() → 写入 ES
    └── insert_knowledgebase() → 写入 PostgreSQL

用户提问
    │
    ▼
chat_on_docs API
    │
    ├── retrieve_content(user_id, question)
    │   └── Dealer.retrieval()
    │       ├── 生成问题向量 (q_1024_vec)
    │       ├── 全文检索 (content_ltks match)
    │       ├── 向量检索 (knn cosineSimilarity)
    │       ├── 融合分数 (0.05 keyword + 0.95 vector)
    │       └── Rerank → 返回 Top-K chunks
    │
    └── get_chat_completion() → SSE 流式返回
        ├── 构建 Prompt（检索内容 + 文档内容）
        ├── LLM 流式生成 (deepseek-r1)
        ├── 生成推荐问题 (qwen2.5-7b)
        ├── 写入 messages 表
        └── 更新 sessions 表
```

## 关键技术决策

| 决策点 | 选择 | 原因 |
|--------|------|------|
| Web 框架 | FastAPI | 异步支持、自动文档、类型安全 |
| 数据库 | PostgreSQL | 成熟的关系型数据库，JSON 支持好 |
| 检索引擎 | Elasticsearch 8.x | 全文检索+向量检索一体，支持混合搜索 |
| 缓存 | Redis | 高性能，适合临时文档存储 |
| 向量模型 | text-embedding-v3 (1024d) | 阿里云 DashScope，中文效果好 |
| 对话模型 | deepseek-r1 | 支持推理链（thinking），中文能力强 |
| 认证方案 | JWT (fastapi_jwt) | 无状态，适合 API 服务 |
| 文档解析 | 自研 DeepDOC | 支持 PDF OCR、表格提取、多格式 |

## 学习建议

1. **按阶段顺序推进**：不跳过前面的基础直接写对话逻辑
2. **每个 checkbox 独立实现和测试**：写完一个验证一个
3. **先跑通核心链路**：文档上传 → ES检索 → LLM回答，其余功能后续补充
4. **理解数据流**：文档的 chunks 在 ES 中存什么字段、查询时怎么召回
5. **重点关注混合检索**：这是 RAG 系统的核心，关键词+向量的融合策略决定了召回质量
6. **流式输出很重要**：用户体验的关键，SSE 格式要正确
