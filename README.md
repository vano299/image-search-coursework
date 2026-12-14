# Веб-сервис семантического поиска изображений товаров по текстовому описанию

Курсовая работа по дисциплине «Прикладные интеллектуальные системы» (БГУИР, ИИТ, ФКТ).
Пользователь вводит описание товара (по-русски или по-английски) и получает наиболее похожие фотографии из библиотеки.

**Как это работает.** Изображения товаров кодируются моделью CLIP ViT-B/32 в векторы (один раз, в Google Colab) и сохраняются в индекс FAISS. Текстовый запрос кодируется мультиязычным текстовым энкодером в то же векторное пространство, после чего ищутся ближайшие изображения.

## Структура репозитория

```
├── notebooks/semantic_image_search_colab.ipynb  # данные, EDA, индекс, baseline, метрики, анализ ошибок (Colab)
├── src/
│   ├── config.py      # настройки (переменные окружения)
│   ├── engine.py      # поисковый движок: модель + FAISS + база миниатюр
│   ├── api.py         # REST API на FastAPI (/health, /search), журнал запросов
│   └── ui.py          # веб-интерфейс на Gradio, работает через REST API
├── tests/test_api.py  # автотесты API
├── data/              # сюда кладутся index.faiss и meta.db (в репозиторий не входят)
├── logs/              # журнал запросов requests.log (JSON Lines)
├── Dockerfile, docker-compose.yml, run_local.bat
└── .github/workflows/ci.yml                      # тесты и сборка Docker-образа
```

## Шаг 1. Подготовка данных и индекса (один раз, Google Colab)

1. Откройте `notebooks/semantic_image_search_colab.ipynb` в [Google Colab](https://colab.research.google.com) (`File → Upload notebook`), включите GPU (`Runtime → Change runtime type → T4 GPU`).
2. Для проверки оставьте `N_IMAGES = 20000`, запустите все ячейки по порядку. Затем увеличьте `N_IMAGES` (100 000, 1 000 000 и больше) и запустите ячейки 4–13 заново: загрузка продолжится с места остановки.
3. После ячейки 13 на Google Drive в папке `MyDrive/image_search` появятся `index.faiss` и `meta.db`. Скачайте их и положите в папку `data/`.
4. Таблицы и графики для пояснительной записки лежат в `MyDrive/image_search/results/`.

## Шаг 2. Запуск системы одной командой (Docker)

```bash
docker compose up --build
```

- Веб-интерфейс: http://localhost:7860
- REST API и документация OpenAPI: http://localhost:8000/docs
- Журнал запросов, ответов и времени обработки: `logs/requests.log`

## Запуск без Docker (Windows)

Нужен Python 3.10+. Двойной клик по `run_local.bat` (устанавливает библиотеки, запускает API и интерфейс). Или вручную:

```bash
pip install -r requirements.txt
python -m uvicorn src.api:app --port 8000      # терминал 1
python -m src.ui                                # терминал 2
```

## Пример обращения к API

```bash
curl -X POST http://localhost:8000/search -H "Content-Type: application/json" \
     -d '{"query": "чёрная кожаная сумка", "top_k": 5, "include_thumbnails": false}'

curl http://localhost:8000/health
```

## Тесты

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Оценка качества

Протокол, метрики (Hit@10 — основная, MRR@10, nDCG@10, Recall@10), baseline (TF-IDF по названиям), сравнение моделей, анализ ошибок и измерение производительности описаны и выполняются в ноутбуке. Итоговые значения — в `results/results_test.csv` (подставить в таблицу ниже после запуска).

| Система | Hit@10 | MRR@10 | nDCG@10 |
|---|---|---|---|
| Baseline: TF-IDF по названиям | — | — | — |
| CLIP ViT-B/32 + оригинальный текстовый энкодер | — | — | — |
| CLIP ViT-B/32 + мультиязычный текстовый энкодер (основная) | — | — | — |

## Данные

Используется открытый датасет (по умолчанию Marqo-GS-10M, Hugging Face). Лицензия и условия использования указаны в карточке датасета; данные применяются только в учебных целях.

## Бесплатная публикация на Hugging Face Spaces
Файлы для публикации лежат в `deploy/huggingface/` (см. `HOW_TO_DEPLOY.txt`). Подходит для библиотеки до ~200 тыс. изображений.
