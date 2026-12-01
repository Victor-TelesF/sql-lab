FROM python:3.13-slim-trixie

RUN apt-get update \
    && apt-get install -y --no-install-recommends postgresql-client-17 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.12.3 /uv /usr/local/bin/uv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 UV_NO_CACHE=1
WORKDIR /lab

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --only-group bootstrap --no-install-project

COPY lab.py bootstrap.py ./
COPY seeds/ seeds/
COPY domains/ domains/
COPY migrations/ migrations/
COPY validation/ validation/
COPY real_data/ real_data/

CMD ["/lab/.venv/bin/python", "bootstrap.py"]
