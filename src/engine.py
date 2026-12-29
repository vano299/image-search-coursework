"""Поисковый движок: текстовый запрос -> вектор -> ближайшие изображения в индексе FAISS."""
import base64
import sqlite3
import threading
from pathlib import Path
from typing import Dict, List


class SearchEngine:
    """Загружает индекс FAISS, базу миниатюр (SQLite) и текстовую модель.

    Тяжёлые библиотеки импортируются внутри конструктора, чтобы API можно было
    тестировать без установки torch/faiss (в тестах подставляется поддельный движок).
    """

    def __init__(self, data_dir, text_model: str, nprobe: int = 32):
        import faiss
        from sentence_transformers import SentenceTransformer

        data_dir = Path(data_dir)
        index_path = data_dir / "index.faiss"
        db_path = data_dir / "meta.db"
        for path in (index_path, db_path):
            if not path.exists():
                raise FileNotFoundError(
                    f"Не найден файл {path}. Скачайте index.faiss и meta.db из папки "
                    f"image_search на Google Drive и положите их в {data_dir}."
                )

        try:
            self.index = faiss.read_index(str(index_path))
        except RuntimeError:
            # На Windows FAISS может не открыть файл, если в пути есть кириллица:
            # читаем файл средствами Python и разбираем индекс из памяти.
            import numpy as np

            with open(index_path, "rb") as f:
                self.index = faiss.deserialize_index(np.frombuffer(f.read(), dtype=np.uint8))
        try:  # для сжатого индекса IVF выставляем число просматриваемых списков
            faiss.extract_index_ivf(self.index).nprobe = nprobe
        except Exception:
            pass

        self._con = sqlite3.connect(str(db_path), check_same_thread=False)
        self._db_lock = threading.Lock()
        self._encode_lock = threading.Lock()
        self.model_name = text_model
        self._model = SentenceTransformer(text_model, device="cpu")

    @property
    def size(self) -> int:
        """Сколько изображений в библиотеке."""
        return int(self.index.ntotal)

    def search(self, query: str, top_k: int) -> List[Dict]:
        """Возвращает top_k ближайших товаров: id, название, сходство и миниатюру (base64)."""
        with self._encode_lock:
            vector = self._model.encode(
                [query], convert_to_numpy=True, normalize_embeddings=True
            ).astype("float32")
        scores, ids = self.index.search(vector, top_k)

        hits = []
        with self._db_lock:
            for score, idx in zip(scores[0], ids[0]):
                if idx < 0:  # индекс вернул меньше результатов, чем запрошено
                    continue
                row = self._con.execute(
                    "SELECT title, thumb FROM items WHERE id=?", (int(idx),)
                ).fetchone()
                if row is None:
                    continue
                title, thumb = row
                hits.append(
                    {
                        "id": int(idx),
                        "title": title,
                        "score": float(score),
                        "thumbnail_b64": base64.b64encode(thumb).decode("ascii"),
                    }
                )
        return hits
