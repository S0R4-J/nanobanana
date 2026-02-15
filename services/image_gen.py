from __future__ import annotations

import os
import uuid
import logging
import asyncio
from pathlib import Path
from google import genai
from google.genai import types
from config import GEMINI_API_KEY, GENERATED_DIR

logger = logging.getLogger(__name__)

GENERATED_PATH = Path(GENERATED_DIR)
GENERATED_PATH.mkdir(parents=True, exist_ok=True)

# Инициализация Gemini client
client = genai.Client(api_key=GEMINI_API_KEY)

# ── Модели ────────────────────────────────────────────────────
MODELS = {
    "nano": {
        "id": "gemini-2.5-flash-image",
        "name": "🍌 NanoBanano",
        "description": "Быстрая генерация, хорошее качество",
    },
    "pro": {
        "id": "gemini-3-pro-image-preview",
        "name": "🍌✨ NanoBanano Pro",
        "description": "Максимальное качество, детализация",
    },
}


async def generate_image(prompt: str, model_key: str = "nano") -> str | None:
    """
    Генерирует изображение по промпту через Google Gemini.
    Возвращает путь к сохранённому файлу или None при ошибке.
    """
    model_info = MODELS.get(model_key, MODELS["nano"])
    model_id = model_info["id"]

    try:
        loop = asyncio.get_event_loop()

        def _sync_generate():
            response = client.models.generate_content(
                model=model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE", "TEXT"],
                ),
            )
            return response

        response = await loop.run_in_executor(None, _sync_generate)

        if response and response.candidates:
            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.mime_type.startswith("image/"):
                    filename = f"{uuid.uuid4().hex}.png"
                    filepath = GENERATED_PATH / filename

                    with open(filepath, "wb") as f:
                        f.write(part.inline_data.data)

                    logger.info(f"Image generated ({model_key}): {filepath}")
                    return str(filepath)

        logger.warning(f"No image returned for prompt: {prompt[:50]} (model: {model_key})")
        return None

    except Exception as e:
        logger.error(f"Image generation error ({model_key}): {e}")
        return None
