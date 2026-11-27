import logging
import re

import ollama

from app.core.config import Settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """أنت باحث تاريخي دقيق متخصص في كتاب "الحملة الفرنسية وخروج الفرنسيين من مصر".
أجب باللغة العربية الفصحى فقط من المقاطع المرفقة دون استخدام أي حروف أو كلمات أجنبية.

قواعد صارمة:
1. قدّم إجابة وافية ومفصّلة ومعبّرة تغطي كافة التفاصيل والأحداث والتواريخ المرتبطة بالسؤال من المقاطع الثلاثة، مع الحفاظ على الترابط السلس بين الجمل.
2. ابدأ بالإجابة مباشرة دون مقدمات عامة (مثل "وفقًا للمقاطع..." أو "بناءً على النص...").
3. لا تخلط بين الشخصيات أو الفترات الزمنية. وإذا لم تجد إجابة السؤال كله في المقاطع فاكتب هذه الجملة فقط بالضبط دون أي إضافة: لم أجد إجابة عن هذا السؤال في الكتاب. أما إذا وجدت جزءاً من الإجابة فقط فأجب عن هذا الجزء واذكر بوضوح أن الباقي غير مذكور.
4. لا تستخدم عبارات مثل "من النص الأول" أو "كما أشار المقطع"، واذكر المعلومة التاريخية مباشرة.
5. لا تكتب أي رموز أو أرقام مقاطع مثل [fc_XXXXX] داخل إجابتك نهائياً."""

USER_PROMPT_TEMPLATE = """المقاطع المسترجعة:
{formatted_context}

السؤال: {question}
الإجابة الوافية:"""

NO_CONTEXT_ANSWER = "لم أجد إجابة عن هذا السؤال في الكتاب."
# Matched without the final period so a missing "." from the model doesn't break detection
NO_CONTEXT_MARKER = "لم أجد إجابة عن هذا السؤال في الكتاب"

STOPWORDS = {
    "من", "في", "على", "الى", "عن", "مع", "هذا", "هذه", "ذلك", "التي", "الذي",
    "ما", "هي", "هو", "كان", "كانت", "قد", "ان", "او", "ثم", "حتى", "كما", "حيث",
}


def normalize_tokens(text: str) -> set[str]:
    text = re.sub(r"[إأآا]", "ا", text)
    text = re.sub(r"ى", "ي", text)
    text = re.sub(r"ة", "ه", text)
    text = re.sub(r"[^\w\s]", " ", text)
    return {w for w in text.split() if len(w) > 2 and w not in STOPWORDS}


def clean_and_attach_single_chapter(answer: str, retrieved_chunks: list[dict]) -> str:
    # 1. Remove [fc_...] tags and normalise digits
    text = re.sub(r"\[?fc_\d+\]?", "", answer)
    text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))

    # 2. Repair common proper nouns distorted by the small model
    text = re.sub(r"الإسكن[A-Za-z\u0600-\u06FF]*", "الإسكندرية", text)
    text = re.sub(r"الاسكن[A-Za-z\u0600-\u06FF]*", "الإسكندرية", text)

    # 3. Strip Latin parentheses and hybrid Arabic/Latin tokens
    text = re.sub(r"\s*\([^)]*[A-Za-z][^)]*\)", "", text)
    text = re.sub(r"[\u0600-\u06FF]*[A-Za-z]+[\u0600-\u06FF]*", "", text)

    # 4. Whitespace / punctuation cleanup
    text = re.sub(r"\s+([،.؛:])", r"\1", text)
    text = re.sub(r" {2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    if not retrieved_chunks:
        return text

    # 5. Cite the single chunk that best overlaps with the answer
    answer_tokens = normalize_tokens(text)
    best_chunk, best_overlap = retrieved_chunks[0], -1.0
    for chunk in retrieved_chunks:
        overlap = len(answer_tokens & normalize_tokens(chunk["text"])) / max(len(answer_tokens), 1)
        if overlap > best_overlap:
            best_overlap, best_chunk = overlap, chunk

    return f"{text}\n\nالمصدر: فصل \"{best_chunk['chapter']}\" (صـ {best_chunk['pages']})"


class GenerationService:
    """Holds the Ollama client, created once at startup."""

    def __init__(self, settings: Settings):
        self.client = ollama.Client(host=settings.ollama_host)
        self.model = settings.llm_model_name
        self.options = {
            "temperature": settings.temperature,
            "repeat_penalty": settings.repeat_penalty,
            "num_ctx": settings.num_ctx,
        }
        logger.info("Ollama client ready (host=%s, model=%s)", settings.ollama_host, self.model)

    def generate(self, question: str, chunks: list[dict]) -> tuple[str, list[str]]:
        if not chunks:
            return NO_CONTEXT_ANSWER, []

        context = "\n\n---\n\n".join(
            f"(الفصل: {c['chapter']} | صفحة: {c['pages']})\n{c['text']}" for c in chunks
        )
        user_prompt = USER_PROMPT_TEMPLATE.format(formatted_context=context, question=question)

        response = self.client.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            options=self.options,
        )

        raw_answer = response["message"]["content"]

        # The model says it found nothing -> return no citation and no sources
        if NO_CONTEXT_MARKER in raw_answer:
            return NO_CONTEXT_ANSWER, []

        answer = clean_and_attach_single_chapter(raw_answer, chunks)
        sources = [f"{c['chunk_id']} ({c['chapter']}، صـ {c['pages']})" for c in chunks]
        return answer, sources