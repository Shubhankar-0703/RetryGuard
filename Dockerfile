FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY retryguard/ ./retryguard/

RUN python -m pip install --no-cache-dir .

COPY configs/ ./configs/
COPY scripts/ ./scripts/

RUN groupadd --system retryguard \
    && useradd --system --gid retryguard retryguard

USER retryguard

ENV RETRYGUARD_BIND_HOST=0.0.0.0

EXPOSE 8000 8001 8002 8003 8004 8005

ENTRYPOINT ["python", "-m", "retryguard.lab.runner"]

CMD ["gateway"]
