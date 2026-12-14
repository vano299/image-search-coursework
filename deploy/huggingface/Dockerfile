# Dockerfile для Hugging Face Spaces (один контейнер: API + веб-интерфейс)
FROM python:3.11-slim

RUN useradd -m -u 1000 user
ENV HOME=/home/user \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/home/user/.cache/huggingface \
    DATA_DIR=/home/user/app/data \
    LOG_DIR=/home/user/app/logs \
    API_URL=http://127.0.0.1:8000

WORKDIR /home/user/app
RUN chown user:user /home/user/app

# CPU-сборка PyTorch (видеокарта для поиска не нужна)
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

USER user
# Модель скачивается при сборке образа: запуск после «сна» Space быстрее
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/clip-ViT-B-32-multilingual-v1')"

COPY --chown=user src ./src
COPY --chown=user start.sh .
COPY --chown=user data ./data

EXPOSE 7860
CMD ["bash", "start.sh"]
