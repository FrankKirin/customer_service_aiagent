FROM python:3.11-slim

# 从官方镜像复制 uv
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV UV_NO_DEV=1
ENV UV_LINK_MODE=copy

# 安装生产依赖
RUN uv sync --frozen --no-dev --no-install-project

# 复制项目源代码
COPY . .

# 创建非root用户
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/core/chroma_db \
    && chown -R appuser:appuser /app

USER appuser

ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8000

# 注意：这里 app.main:app 是启动入口示例，
# 必须替换成你项目现有的 FastAPI 实际导入路径。
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]