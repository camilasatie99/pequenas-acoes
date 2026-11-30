# Imagem única: API Flask em /api e o site na mesma porta.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PA_BANCO=/dados/pequenas-acoes.db

WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/app backend/app
COPY index.html ./
COPY css css
COPY js js

RUN useradd --create-home pa && mkdir -p /dados && chown pa /dados
USER pa
WORKDIR /app/backend
EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "90", "--preload", "app:create_app()"]
