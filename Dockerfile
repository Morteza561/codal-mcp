FROM ghcr.io/astral-sh/uv:0.11.31-python3.12-trixie-slim@sha256:d3d67a376d2d6185601512150180c74feeb84214c6b55e7c8693431332d86a40
WORKDIR /app
ENV UV_LINK_MODE=copy UV_NO_CACHE=1 PYTHONDONTWRITEBYTECODE=1
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY README.md LICENSE ./
COPY src/ src/
RUN uv sync --locked --no-dev --no-editable && .venv/bin/python -c "from codal_mcp.server import TOOLS; assert len(TOOLS)==5"
USER 65532:65532
EXPOSE 8000
CMD ["/app/.venv/bin/codal-mcp"]
