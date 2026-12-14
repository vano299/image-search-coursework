#!/bin/bash
set -e
# 1) REST API во внутреннем порту 8000
uvicorn src.api:app --host 127.0.0.1 --port 8000 &
# 2) ждём, пока API загрузит индекс и модель
until python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" 2>/dev/null; do
  sleep 2
done
# 3) веб-интерфейс на порту 7860 (его показывает Hugging Face)
exec python -m src.ui
