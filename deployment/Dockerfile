# Multi-stage build. Build from the repo root:  docker build -f deployment/Dockerfile -t ragshield-lab .
FROM python:3.11-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 API_URL=http://127.0.0.1:8006
COPY --from=builder /install /usr/local
COPY . .
RUN useradd -m -u 1000 app && chown -R app /app && chmod +x deployment/start.sh
USER app
EXPOSE 8053 8006
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8006/health',timeout=4).status==200 else 1)"
CMD ["sh", "deployment/start.sh"]
