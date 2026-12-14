"""Веб-интерфейс (Gradio). Обращается к системе только через REST API.

Запуск:  python -m src.ui   ->  http://127.0.0.1:7860
"""
import base64
import io

import gradio as gr
import requests
from PIL import Image

from . import config


def search_ui(query, top_k):
    """Основной сценарий: ввести описание -> получить галерею товаров со сходством."""
    query = (query or "").strip()
    if not query:
        raise gr.Error("Введите текстовое описание товара.")

    try:
        response = requests.post(
            f"{config.API_URL}/search",
            json={"query": query, "top_k": int(top_k)},
            timeout=60,
        )
    except requests.RequestException:
        raise gr.Error("Сервис поиска недоступен. Проверьте, что API запущен.")

    if response.status_code == 422:
        raise gr.Error("Некорректный запрос: проверьте длину и содержание описания.")
    if response.status_code != 200:
        raise gr.Error(f"Ошибка сервиса поиска (код {response.status_code}).")

    data = response.json()
    gallery = []
    for hit in data["hits"]:
        image = Image.open(io.BytesIO(base64.b64decode(hit["thumbnail_b64"])))
        gallery.append((image, f"{hit['title'][:70]} · сходство {hit['score']:.2f}"))

    if not gallery:
        return [], "Ничего не найдено. Попробуйте переформулировать запрос."
    return gallery, f"Найдено результатов: {len(gallery)} · время поиска: {data['took_ms']:.0f} мс"


with gr.Blocks(title="Семантический поиск изображений товаров") as demo:
    gr.Markdown(
        "# Семантический поиск изображений товаров\n"
        "Опишите товар текстом (по-русски или по-английски) — сервис найдёт наиболее "
        "похожие фотографии. Число рядом с названием — сходство запроса и изображения (CLIP)."
    )
    with gr.Row():
        query = gr.Textbox(label="Описание товара", placeholder="например: чёрная кожаная сумка на плечо", scale=4)
        top_k = gr.Slider(6, 48, value=24, step=6, label="Сколько результатов", scale=1)
    button = gr.Button("Найти", variant="primary")
    status = gr.Markdown()
    gallery = gr.Gallery(label="Результаты", columns=6, height="auto")

    button.click(search_ui, [query, top_k], [gallery, status])
    query.submit(search_ui, [query, top_k], [gallery, status])

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
