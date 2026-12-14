FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 DATA_DIR=/app/data LOG_DIR=/app/logs

# CPU-сборка PyTorch: образ получается заметно меньше, видеокарта для поиска не нужна
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Текстовая модель скачивается при сборке, чтобы контейнер стартовал быстро
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/clip-ViT-B-32-multilingual-v1')"

COPY src ./src
EXPOSE 8000 7860
CMD ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
