import logging
import re

import chromadb
from sentence_transformers import SentenceTransformer

from app.core.config import Settings

logger = logging.getLogger(__name__)

# Same hints used in the notebook (2.4)
CHAPTER_HINTS = {
    "غزو مصر": ["وصول", "وصلت", "غزو", "احتلال", "نابليون", "بونابرت", "محمد كريم", "شبراخيت", "امبابه", "ابي قير"],
    "سيرة منو": ["سيره", "نشاه", "تدرج", "مناصبه", "حياته", "بداياته"],
    "التجربة الاستعمارية": ["اصلاحات", "الديوان", "الضرائب", "المجمع العلمي", "كليبر", "مستعمره"],
    "خروج الفرنسيين": ["خروج", "جلاء", "مفاوضات", "العريش", "استسلام", "رحيل", "فريان", "لانوس"],
    "أثر التجربة الاستعمارية": ["بعد رحيل", "نتائج الحمله", "التجربه الاستعماريه"],
}


def _normalize(text: str) -> str:
    text = re.sub(r"[إأآا]", "ا", text)
    text = re.sub(r"ى", "ي", text)
    text = re.sub(r"ة", "ه", text)
    return text


def detect_chapter_boost(question: str) -> str | None:
    norm = _normalize(question)
    best_chapter, max_hits = None, 0
    for chapter, keywords in CHAPTER_HINTS.items():
        hits = sum(1 for kw in keywords if kw in norm)
        if hits > max_hits:
            max_hits = hits
            best_chapter = chapter
    return best_chapter


class RetrievalService:
    """Loads the persisted Chroma store and the embedding model once at startup."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = chromadb.PersistentClient(path=str(settings.vector_store_path))
        self.collection = self.client.get_collection(name=settings.collection_name)
        self.embed_model = SentenceTransformer(settings.embed_model_name)
        logger.info(
            "Vector store loaded from %s (%d chunks)",
            settings.vector_store_path,
            self.collection.count(),
        )

    def retrieve(self, question: str, top_k: int | None = None) -> list[dict]:
        top_k = top_k or self.settings.top_k
        query_vec = self.embed_model.encode(
            [f"query: {question}"], normalize_embeddings=True
        ).tolist()

        results = self.collection.query(
            query_embeddings=query_vec,
            n_results=self.settings.candidate_pool_size,
            include=["documents", "metadatas", "distances"],
        )

        boosted_chapter = detect_chapter_boost(question)

        candidates = []
        for cid, doc, meta, dist in zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            sim = 1 - dist
            boost = self.settings.chapter_boost_delta if boosted_chapter and meta["chapter"] == boosted_chapter else 0.0
            pages = (
                f"{meta['start_page']}-{meta['end_page']}"
                if meta["start_page"] != meta["end_page"]
                else str(meta["start_page"])
            )
            candidates.append({
                "chunk_id": cid,
                "chapter": meta["chapter"],
                "pages": pages,
                "similarity": round(sim, 4),
                "adjusted_score": round(sim + boost, 4),
                "text": doc,
            })

        if not candidates:
            return []

        candidates.sort(key=lambda x: x["adjusted_score"], reverse=True)

        # Cross-chapter diversification (same logic as the notebook)
        selected = [candidates[0]]
        selected_ids = {candidates[0]["chunk_id"]}
        first_chapter = candidates[0]["chapter"]

        for item in candidates[1:]:
            if item["chapter"] != first_chapter:
                selected.append(item)
                selected_ids.add(item["chunk_id"])
                break

        for item in candidates[1:]:
            if len(selected) >= top_k:
                break
            if item["chunk_id"] not in selected_ids:
                selected.append(item)
                selected_ids.add(item["chunk_id"])

        return selected
