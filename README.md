# reading-backend（FastAPI 后端）

英语阅读学习 App 的服务端。

**回顶层**：[`D:\Flutter\project\README.md`](../README.md)

镜像 panzhang-backend 的 4 层结构（api → services → repositories → models + schemas + dependencies）。

## 技术栈详解

| 依赖 | 版本 | 作用 | 选型理由 |
|---|---|---|---|
| **fastapi** | 0.115 | Web 框架 | 异步、自动 OpenAPI、SSE 流式响应；Depends 注入 |
| **sqlalchemy[asyncio]** | 2.0.36 | ORM async | 与 FastAPI async 完美搭配；类型注解 + Mapped[] |
| **aiomysql** | 0.2.0 | MySQL async 驱动 | SQLAlchemy async 官方推荐 |
| **pymysql** | 1.1.1 | MySQL sync 驱动 | bootstrap 阶段用（创建数据库 + 灌 mock） |
| **pydantic** | 2.9 | 数据校验 | FastAPI 内置；Generic[T] + Response[T] 范型 |
| **pydantic-settings** | 2.6 | .env 配置 | type hints + 校验 |
| **python-jose[cryptography]** | 3.3 | JWT 签发/校验 | HS256 算法；access+refresh 双 token |
| **passlib[bcrypt]** | **未使用**（bug） | - | 1.7.4 与 bcrypt 4.x 不兼容，**改用 bcrypt 直调** |
| **bcrypt** | 4.0.1 | 密码 hash | 直调 bcrypt.hashpw / bcrypt.checkpw，避开 passlib |
| **python-multipart** | 0.0.12 | form data 解析 | FastAPI form 上传 |
| **email-validator** | 2.2 | 邮箱格式校验 | 备用（用户表加 email 时用） |
| **uvicorn[standard]** | 0.32 | ASGI 服务器 | 含 httptools/uvloop，性能最好 |
| **python-dotenv** | 1.0 | .env 解析 | `dotenv_values()` 给 mock 工具用 |

### 主动**没**用
- **SQLAlchemy 1.x 同步模式**：本项目 I/O 密集（多次 await DB），用 async 才不会阻塞事件循环
- **pydantic 1.x**：v2 性能提升 50%，自动类型转换更强
- **Alembic**：作业时间紧，用 `Base.metadata.create_all` 启动建表；生产应该加 migration
- **Beanie / MongoDB**：题目要求关系型数据，用 SQL + Drift 更匹配移动端
- **Docker**：作业时间紧，未做容器化（README 末尾给方案）
- **OAuth2 / OIDC**：题目没要求用户名密码登录，简单 JWT 就够

---

## 目录结构

```
reading-backend/
├── app/                              # 应用包
│   ├── __init__.py
│   ├── main.py                       # FastAPI 实例 + lifespan
│   ├── config.py                     # Settings (.env 加载)
│   ├── database.py                   # AsyncEngine + Base + get_db_session()
│   ├── dependencies.py               # get_*_repo / get_*_service + get_current_user(JWT)
│   ├── mock_data.py                  # 启动时 seed admin + 30 生词 + 8 收藏 + 50 文章
│   │
│   ├── models/                       # SQLAlchemy ORM
│   │   ├── user.py
│   │   ├── article.py                # 字段：title/content/category/difficulty/version
│   │   ├── reading_progress.py       # 字段：last_position/completion_rate/is_completed/version
│   │   ├── vocabulary.py
│   │   └── favorite.py
│   │
│   ├── schemas/                      # Pydantic
│   │   ├── common.py                 # Response[T] 泛型 / ListResponse / TokenResponse
│   │   ├── auth.py                   # AuthRequest / RefreshRequest / UserPublic
│   │   ├── article.py
│   │   ├── sync.py                   # SyncChange / SyncPushResult / SyncPullResult
│   │   └── stats.py
│   │
│   ├── repositories/                 # 数据访问
│   │   ├── user_repo.py
│   │   ├── article_repo.py           # list_published / get / upsert
│   │   ├── reading_progress_repo.py
│   │   ├── vocabulary_repo.py
│   │   └── favorite_repo.py
│   │
│   ├── services/                     # 业务逻辑
│   │   ├── user_service.py           # register / login / refresh + bcrypt
│   │   ├── article_service.py
│   │   ├── sync_service.py           # ★ push/pull + last-write-wins
│   │   └── stats_service.py
│   │
│   ├── api/                          # FastAPI 路由
│   │   ├── __init__.py               # api_router 聚合
│   │   ├── auth.py                   # /api/auth/{register,login,refresh}
│   │   ├── articles.py               # /api/articles
│   │   ├── sync.py                   # /api/sync/{push,pull}
│   │   └── stats.py                  # /api/stats
│   │
│   └── utils/
│       └── jwt_utils.py              # create_access_token / create_refresh_token / hash_password
│
├── static/                           # debug 工具
│   └── debug.html                    # 自制 HTML 调试页（替代 Swagger UI CDN 问题）
│
├── tools/                            # 工具脚本
│   └── check_hash.py                 # 一次性补 admin / 看 articles
│
├── .env.example                      # 配置模板
├── requirements.txt
├── README.md
└── DEBUG.md                          # 调试经验沉淀
```

---

## 数据库表设计

### users
| 字段 | 类型 | 说明 |
|---|---|---|
| id | BIGINT PK | 自增 |
| username | VARCHAR(50) UNIQUE | 用户名 |
| password_hash | VARCHAR(255) | bcrypt $2b$12$ 哈希 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

### articles
| 字段 | 类型 | 说明 |
|---|---|---|
| id | BIGINT PK | 自增 |
| title | VARCHAR(255) | 标题 |
| content | LONGTEXT | Markdown 正文 |
| category | ENUM('tech','business','culture','daily') | 分类 |
| difficulty | ENUM('beginner','intermediate','advanced') | 难度 |
| word_count | INT UNSIGNED | 字数 |
| is_published | TINYINT(1) | 是否发布 |
| version | INT UNSIGNED | last-write-wins 冲突解决用 |
| created_at / updated_at | DATETIME(6) | 微秒精度 |

### reading_progress
- 联合 unique key: (user_id, article_id)
- 字段：last_position, completion_rate, total_read_time, is_completed, version

### vocabulary
- 字段：user_id, word, definition, context_sentence, article_id, version
- article_id 可空（单词可能与文章无关）

### favorites
- 联合 unique key: (user_id, article_id)
- 字段：user_id, article_id, version

### 表设计原则
- **每张表都有 `version` 字段** —— 同步冲突解决用
- **所有时间字段用 `DATETIME(6)` 微秒精度** —— 同步增量边界准确
- **外键 ON DELETE CASCADE** —— 删除用户自动清理数据
- **不存任何客户端生成的 UUID** —— 全部用服务端自增 BIGINT

---

## 同步机制（last-write-wins by version）

### 客户端 → 服务端（push）

```
POST /api/sync/push
Body:
{
  "changes": [
    {
      "table": "reading_progress",
      "record_id": 1,                    // 客户端本地 id
      "operation": "update",
      "payload": {
        "id": 12,                       // 服务端 id（insert 时为 null）
        "user_id": 1,
        "article_id": 5,
        "last_position": 1200,
        ...
        "version": 3                     // 客户端当前 version
      },
      "version": 4,                       // 推送时的 version
      "updated_at": "2026-07-16T..."
    }
  ]
}

Response:
{
  "data": {
    "merged": [
      {"table":"reading_progress", "record_id":1, "server_id":12, "version":4}
    ],
    "conflicts": [
      {"table":"...", "record_id":2, "server_record":{...}, "version":3}
    ]
  }
}
```

**冲突规则**：
- 服务端读现有 `version`（假设 `server_v`）
- 客户端推送 `version` `c_v`
- 如果 `c_v >= server_v` → 服务端写入（merged）
- 如果 `c_v < server_v` → 服务端记录冲突（conflicts），客户端决定怎么处理

### 服务端 → 客户端（pull）

```
POST /api/sync/pull
Body:
{
  "last_sync_times": {
    "articles": "2026-07-16T10:00:00Z",   // 上次 pull 时间戳
    "reading_progress": "2026-07-16T10:00:00Z",
    "vocabulary": "2026-07-16T10:00:00Z",
    "favorites": "2026-07-16T10:00:00Z"
  }
}

Response:
{
  "data": {
    "articles": [...],          // updated_at > last_sync 的
    "reading_progress": [...],
    "vocabulary": [...],
    "favorites": [...],
    "server_time": "2026-07-16T11:00:00Z"  // 客户端更新本地 last_sync
  }
}
```

---

## 关键代码路径

### 1. `app/main.py` lifespan

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_database()      # init engine + create_all
    await generate_mock_data() # seed admin + 50 articles + 30 vocab + ...
    yield
    await close_database()
```

### 2. `app/services/sync_service.py` push

```python
async def push(self, user_id, changes):
    merged, conflicts = [], []
    for ch in changes:
        if ch.table == "reading_progress":
            row, ok = await self.progress.upsert(user_id, ...)
            if ok: merged.append(...)
            else: conflicts.append(...)
    return SyncPushResult(merged=merged, conflicts=conflicts)
```

### 3. `app/repositories/reading_progress_repo.py` upsert

```python
async def upsert(self, user_id, article_id, payload, client_version):
    existing = await self.get(user_id, article_id)
    if existing is None:
        # INSERT, version=client_version+1
        ...
    elif client_version >= existing.version:
        # UPDATE
        existing.version = max(existing.version, client_version) + 1
        ...
    else:
        # 冲突
        return existing, False
```

---

## 启动

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env       # 修改 DATABASE_URL / SECRET_KEY
python -m uvicorn app.main:app --host 0.0.0.0 --port 8089
```

启动后 `http://127.0.0.1:8089/docs`（debug=true 时）有 Swagger UI。

**Mock 数据默认开启**：`ENABLE_MOCK_DATA=true`，启动时自动 seed 50 篇文章（增量模式，旧数据保留）。

---

## 已知技术债

### 中优先级
1. **Alembic migration 未集成**：用 `Base.metadata.create_all` 启动建表。生产应该用 alembic autogenerate
2. **bcrypt 直接调绕开 passlib**：`passlib 1.7.4 + bcrypt 4.x` 有兼容 bug。改用 `bcrypt.hashpw / checkpw` 直调
3. **Mock data 函数 `_session_factory` 引用 bug**：早期 `from app.database import _session_factory` 拿到的是 import 时的 None。改为 `import app.database as _db; _db._session_factory` 拿最新值
4. **`from sqlalchemy import ...` 局部 import 副作用**：函数内 `from sqlalchemy import delete` 让整个 sqlalchemy 名字都变 local，`select` 后续会变 UnboundLocalError。修复：把所有用到的名字都列在 import 行
5. **mock_data 启动**用 `__init__` 顶层 `from app.database import _engine, _session_factory`（None 占位）→ 修改为模块级 import `app.database as _db`

### 低优先级
6. **favorites push 后回写 `id`**：Flutter 端 `_applyMerged` 用 `id` 找本地记录（`serverId`），但 `SyncService.push` 没在 merged 里返回 fav 的 `id`（mock_data 没设 serverId 字段）。需要 mock_data 给 favorite 也设置 serverId
7. **stats streak_days 计算**：根据 `updated_at` 日期去重算「连续天数」。如果用户跨时区或凌晨活跃会算错
8. **Pull 写入本地用 `INSERT OR REPLACE`**（`insertOnConflictUpdate`）：如果服务端 version < 本地，会覆盖本地。应该用 `max(existing, server)` 但当前实现是覆盖
9. **vocabulary 唯一性靠服务端 word 查重**：但 Flutter 端 DAO 是 `word` 字段唯一约束。同步时如果两端都加同词会冲突

### 极低优先级
10. **未做请求日志中间件**：只有 SQLAlchemy echo=True 看 SQL 日志
11. **未做 CORS 限制**：`allow_origins=["*"]` 仅 dev 用
12. **未做 API rate limit**：移动端无需，但服务端应该防滥用
13. **`mock_data.py` 字符串里含 `—` (em-dash)**：Python 源文件必须 UTF-8 编码（Windows GBK 终端会显示乱码但不影响功能）
14. **SwiftShader** 启动慢：模拟器在 ARM Mac 上首次启动要 1-2 分钟

---

## 测试与质量

```bash
# 没写（作业时间紧）
pytest                  # 应在 tests/ 目录
```

未来要加：
- pytest-asyncio + httpx.AsyncClient 测 API
- factory_boy 生成测试 fixture
- 测试用 sqlite 内存数据库

---

## CI/CD 与部署

### Docker（已实现）

提供了 4 个文件：

| 文件 | 作用 |
|---|---|
| `Dockerfile` | 多阶段构建（builder + slim），阿里云 Debian 源加速，2 workers |
| `docker-compose.yml` | MySQL 8.0 + backend，depends_on healthcheck，2 worker uvicorn |
| `.env.docker` | 部署用的环境变量模板 |
| `.dockerignore` | 排除 `tools/check_hash.py`、`__pycache__` 等 |

#### 一键启动

```powershell
# 1) 准备 .env（docker compose 会自动读取）
copy .env.docker .env

# 2) 启动（首次约 60-90 秒：build + 等 MySQL + 灌 mock 数据）
docker compose up -d --build

# 3) 看日志
docker compose logs -f backend

# 4) 健康检查
curl http://localhost:8089/health
# {"status":"ok","version":"1.0.0"}

# 5) 关闭
docker compose down         # 保留数据卷
docker compose down -v      # 同时删数据卷（危险）
```

#### 网络拓扑

```
[Container reading-mysql] <---- [Container reading-backend]
       :3306                       :8089
            \                          /
             \                        /
          [network: reading-net]    [host port 8089:8089]
                                       (via docker-compose port mapping)
```

`backend` 用 service 名 `mysql` 访问数据库（docker-compose 内置 DNS）。
`HOST: 0.0.0.0` 让 backend 监听所有接口，host 通过 `8089:8089` 端口映射访问。

#### 带 Nginx（HTTPS 反向代理，可选）

```powershell
# 1) 准备 nginx 配置
mkdir -p nginx/conf.d nginx/certs
# 编辑 nginx/conf.d/your-domain.conf
# 把 SSL 证书放到 nginx/certs/

# 2) 启动 + nginx
docker compose --profile with-nginx up -d
```

#### 生产部署清单

- [ ] `.env` 里的 `SECRET_KEY` 改成 32+ 字符随机串
- [ ] `MYSQL_ROOT_PASSWORD` 和 `MYSQL_PASSWORD` 改成强密码
- [ ] `DEBUG=false`（关闭 SQL echo + Swagger UI）
- [ ] `ENABLE_MOCK_DATA=false`（生产不灌假数据）
- [ ] HTTPS：套 Cloudflare / nginx + Let's Encrypt
- [ ] 数据库：阿里云 RDS / AWS RDS MySQL，配置 SSL + 内网连接
- [ ] 监控：Prometheus + Grafana 拉 /metrics（需额外加 `prometheus_fastapi_instrumentator`）
- [ ] 日志：stdout → ELK / Loki（docker logs 收集）

#### Kubernetes 部署（作业时间紧，未实现）

```yaml
# 简化示意：deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: reading-backend
spec:
  replicas: 3
  template:
    spec:
      containers:
        - name: backend
          image: your-registry/reading-backend:latest
          ports: [{containerPort: 8089}]
          env:
            - {name: DATABASE_URL, value: "mysql+aiomysql://..."}
          readinessProbe:
            httpGet: {path: /health, port: 8089}
```

外加 Service + Ingress + HPA（Horizontal Pod Autoscaler）即可弹性扩缩。
