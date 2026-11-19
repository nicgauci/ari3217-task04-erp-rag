FROM python:3.13.5-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ERP_PROJECT=/app ERP_DATA=/data
COPY requirements-container.txt ./
RUN pip install --no-cache-dir -r requirements-container.txt
COPY pyproject.toml ./
COPY src ./src
COPY config ./config
RUN pip install --no-cache-dir --no-deps --no-build-isolation . \
    && useradd --create-home --uid 10001 appuser
USER appuser
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "erp_rag.service:app", "--host", "0.0.0.0", "--port", "8000"]
