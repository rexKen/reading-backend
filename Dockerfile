# 多阶段构建：第一阶段装依赖，第二阶段跑应用
# 参考 panzhang-backend/Dockerfile，按 reading-backend 需求调整：
# - 端口 8000 -> 8089
# - 库名 panzhang -> reading
# - 移除 wechat / uploads 等不需要的环境

FROM python:3.11-slim AS builder

# 设置工作目录
WORKDIR /app

# ===== 换阿里云 Debian 源加速 =====
RUN sed -i 's|deb.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list.d/debian.sources 2>/dev/null \
    || sed -i 's|deb.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list 2>/dev/null \
    || true
RUN sed -i 's|security.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list.d/debian.sources 2>/dev/null \
    || sed -i 's|security.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list 2>/dev/null \
    || true

# 系统依赖（aiomysql 需要 gcc + mysql 客户端库）
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# 复制 requirements 并安装（缓存层）
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt


# === 第二阶段：运行时 ===
FROM python:3.11-slim

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/home/app/.local/bin:$PATH \
    TZ=Asia/Shanghai

# 创建非 root 用户
RUN useradd -m -u 1000 app

WORKDIR /home/app

# 复制 Python 依赖（从 builder）
COPY --from=builder /root/.local /home/app/.local

# 复制项目代码
COPY --chown=app:app app ./app
COPY --chown=app:app static ./static
COPY --chown=app:app requirements.txt ./
COPY --chown=app:app .env.example ./.env.example

USER app

EXPOSE 8089

# 健康检查
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import httpx; r = httpx.get('http://localhost:8089/health'); r.raise_for_status()" || exit 1

# 启动命令
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8089", "--workers", "2"]
