"""REST API сервиса семантического поиска (FastAPI).

Запуск:  uvicorn src.api:app --host 0.0.0.0 --port 8000
Документация OpenAPI формируется автоматически: http://127.0.0.1:8000/docs
"""
import json
import logging
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from . import config

logger = logging.getLogger("image_search")


def setup_logging() -> None:
    """Журнал запросов: консоль + файл logs/requests.log в формате JSON Lines."""
    if logger.handlers:
        return
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(message)s")
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)
    try:
        config.LOG_DIR.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(config.LOG_DIR / "requests.log", encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError:
        logger.warning(json.dumps({"event": "log_file_unavailable"}, ensure_ascii=False))


def log_event(**fields) -> None:
    fields["ts"] = datetime.now(timezone.utc).isoformat()
    logger.info(json.dumps(fields, ensure_ascii=False))


class SearchRequest(BaseModel):
    query: str = Field(..., description="Текстовое описание товара (русский или английский).",
                       examples=["чёрная кожаная сумка на плечо"])
    top_k: int = Field(24, ge=1, le=100, description="Сколько результатов вернуть.")
    include_thumbnails: bool = Field(True, description="Добавлять миниатюры (base64, JPEG).")

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Запрос не должен быть пустым")
        if len(value) > 300:
            raise ValueError("Запрос слишком длинный (максимум 300 символов)")
        return value


class SearchHit(BaseModel):
    id: int = Field(..., description="Идентификатор товара в индексе.")
    title: str = Field(..., description="Название товара.")
    score: float = Field(..., description="Косинусное сходство запроса и изображения (чем больше, тем лучше).")
    thumbnail_b64: Optional[str] = Field(None, description="Миниатюра JPEG в base64.")


class SearchResponse(BaseModel):
    query: str
    top_k: int
    took_ms: float
    hits: List[SearchHit]


class HealthResponse(BaseModel):
    status: str
    items: int
    model: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    if getattr(app.state, "engine", None) is None:
        from .engine import SearchEngine  # тяжёлый импорт только при реальном запуске

        log_event(event="startup", message="loading engine")
        app.state.engine = SearchEngine(config.DATA_DIR, config.TEXT_MODEL, config.NPROBE)
        log_event(event="startup", message="engine ready", items=app.state.engine.size)
    yield


app = FastAPI(
    title="Семантический поиск изображений товаров",
    description="Поиск изображений товаров по текстовому описанию (CLIP + FAISS).",
    version="1.0.0",
    lifespan=lifespan,
)
app.state.engine = None


@app.get("/health", response_model=HealthResponse, tags=["service"], summary="Проверка состояния")
def health(request: Request):
    engine = request.app.state.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Движок поиска ещё не загружен")
    return HealthResponse(status="ok", items=engine.size, model=engine.model_name)


@app.post("/search", response_model=SearchResponse, tags=["search"], summary="Поиск по тексту")
def search(req: SearchRequest, request: Request):
    engine = request.app.state.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Движок поиска ещё не загружен")

    started = time.perf_counter()
    try:
        hits = engine.search(req.query, req.top_k)
    except Exception as exc:  # непредвиденная ошибка движка
        log_event(event="search_error", query=req.query, top_k=req.top_k, error=repr(exc))
        raise HTTPException(status_code=500, detail="Внутренняя ошибка поиска") from exc
    took_ms = (time.perf_counter() - started) * 1000

    if not req.include_thumbnails:
        for hit in hits:
            hit["thumbnail_b64"] = None

    top = hits[0] if hits else None
    log_event(
        event="search",
        query=req.query,
        top_k=req.top_k,
        n_hits=len(hits),
        top1_title=top["title"] if top else None,
        top1_score=round(top["score"], 4) if top else None,
        took_ms=round(took_ms, 1),
    )
    return SearchResponse(query=req.query, top_k=req.top_k, took_ms=round(took_ms, 1),
                          hits=[SearchHit(**h) for h in hits])
