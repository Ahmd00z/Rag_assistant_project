import os

import requests
from dotenv import load_dotenv

load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL")  # set in frontend/.env, never hard-coded
REQUEST_TIMEOUT = 180  # seconds; a local LLM can be slow on CPU


class APIError(Exception):
    """Raised with a user-friendly message when the backend call fails."""


def ask(question: str) -> dict:
    """Send a question to POST /query and return {'answer': str, 'sources': list[str]}."""
    try:
        response = requests.post(
            f"{API_BASE_URL.rstrip('/')}/query",
            json={"question": question},
            timeout=REQUEST_TIMEOUT,
        )
    except requests.exceptions.ConnectionError:
        raise APIError("تعذر الاتصال بالخادم. تأكد من أن الـ backend يعمل ثم حاول مرة أخرى.")
    except requests.exceptions.Timeout:
        raise APIError("استغرق الرد وقتاً أطول من المتوقع. حاول مرة أخرى.")

    if response.status_code == 422:
        raise APIError("السؤال غير صالح. اكتب سؤالاً واضحاً وحاول مرة أخرى.")
    if response.status_code == 503:
        raise APIError("نموذج اللغة غير متاح حالياً. تأكد من تشغيل Ollama.")
    if not response.ok:
        raise APIError(f"حدث خطأ غير متوقع من الخادم (رمز {response.status_code}).")

    return response.json()
