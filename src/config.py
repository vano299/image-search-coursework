"""Настройки сервиса. Все значения можно переопределить переменными окружения."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Папка с артефактами, подготовленными в Colab: index.faiss и meta.db
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
# Папка для журнала запросов (JSON Lines)
LOG_DIR = Path(os.getenv("LOG_DIR", BASE_DIR / "logs"))
# Мультиязычный текстовый энкодер, согласованный с пространством CLIP ViT-B/32
TEXT_MODEL = os.getenv("TEXT_MODEL", "sentence-transformers/clip-ViT-B-32-multilingual-v1")
# Параметр сжатого индекса IVF (на точный Flat-индекс не влияет)
NPROBE = int(os.getenv("NPROBE", "32"))
# Адрес REST API, к которому обращается веб-интерфейс
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
