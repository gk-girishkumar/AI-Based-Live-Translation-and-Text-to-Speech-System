from __future__ import annotations

import json
import os
import urllib.error
import asyncio
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Tuple

from googletrans import Translator as GoogleTranslator

from utils import (
    AUTO_DETECT_LABEL,
    GOOGLE_ENGINE_LABEL,
    SARVAM_ENGINE_LABEL,
    get_google_language_code,
    get_language_name_from_code,
    get_sarvam_code,
)


class TranslationError(Exception):
    pass


@dataclass
class TranslationResult:
    original_text: str
    translated_text: str
    source_language_code: str
    source_language_name: str
    target_language_code: str
    target_language_name: str
    engine_used: str


class TranslationService:
    def __init__(self) -> None:
        self.sarvam_url = os.getenv("SARVAM_TRANSLATE_URL", "https://api.sarvam.ai/translate")
        self.sarvam_api_key = os.getenv("SARVAM_API_KEY", "").strip()
        self.sarvam_timeout = float(os.getenv("SARVAM_TIMEOUT_SECONDS", "20"))

    def detect_language(self, text: str) -> Tuple[str, str]:
        if not text.strip():
            return "unknown", "Unknown"

        try:
            # googletrans uses async HTTP under the hood; avoid reusing the same
            # client/session across multiple `asyncio.run()` invocations (can cause
            # "Event loop is closed" when the previous loop is torn down).
            google = GoogleTranslator()
            detected = asyncio.run(google.detect(text))
            code = (detected.lang or "unknown").lower()
            return code, get_language_name_from_code(code)
        except Exception:
            return "unknown", "Unknown"

    def translate_text(
        self,
        text: str,
        target_language_name: str,
        source_language_name: str = AUTO_DETECT_LABEL,
        preferred_engine: str = GOOGLE_ENGINE_LABEL,
    ) -> TranslationResult:
        cleaned_text = text.strip()
        if not cleaned_text:
            raise TranslationError("No text received for translation.")

        target_code = get_google_language_code(target_language_name)
        detected_code, detected_name = self.detect_language(cleaned_text)

        if source_language_name == AUTO_DETECT_LABEL:
            source_code = detected_code if detected_code != "unknown" else "auto"
            source_name = detected_name
        else:
            source_code = get_google_language_code(source_language_name)
            source_name = source_language_name

        if source_code == target_code:
            return TranslationResult(
                original_text=cleaned_text,
                translated_text=cleaned_text,
                source_language_code=source_code,
                source_language_name=source_name,
                target_language_code=target_code,
                target_language_name=target_language_name,
                engine_used="No translation needed",
            )

        engines = self._build_engine_try_order(preferred_engine)
        errors: List[str] = []

        # If preferred engine fails, automatically try the alternate engine.
        for engine in engines:
            try:
                translated = self._translate_with_engine(
                    engine=engine,
                    text=cleaned_text,
                    source_code=source_code,
                    target_code=target_code,
                )
                if translated.strip():
                    return TranslationResult(
                        original_text=cleaned_text,
                        translated_text=translated.strip(),
                        source_language_code=source_code,
                        source_language_name=source_name,
                        target_language_code=target_code,
                        target_language_name=target_language_name,
                        engine_used=engine,
                    )
            except TranslationError as exc:
                errors.append(f"{engine}: {exc}")

        error_text = " | ".join(errors) if errors else "Unknown translation failure."
        raise TranslationError(error_text)

    @staticmethod
    def _build_engine_try_order(preferred_engine: str) -> List[str]:
        engine = preferred_engine.strip().lower()
        if engine == SARVAM_ENGINE_LABEL.lower():
            return [SARVAM_ENGINE_LABEL, GOOGLE_ENGINE_LABEL]
        return [GOOGLE_ENGINE_LABEL, SARVAM_ENGINE_LABEL]

    def _translate_with_engine(
        self, engine: str, text: str, source_code: str, target_code: str
    ) -> str:
        if engine == GOOGLE_ENGINE_LABEL:
            return self._translate_google(text=text, source_code=source_code, target_code=target_code)
        if engine == SARVAM_ENGINE_LABEL:
            return self._translate_sarvam(text=text, source_code=source_code, target_code=target_code)
        raise TranslationError(f"Unknown engine: {engine}")

    def _translate_google(self, text: str, source_code: str, target_code: str) -> str:
        try:
            source = source_code if source_code != "unknown" else "auto"
            # Avoid session reuse across `asyncio.run()` calls.
            google = GoogleTranslator()
            translated = asyncio.run(google.translate(text, src=source, dest=target_code))
            return translated.text
        except Exception as exc:
            raise TranslationError(f"Google translation failed: {exc}") from exc

    def _translate_sarvam(self, text: str, source_code: str, target_code: str) -> str:
        if not self.sarvam_api_key:
            raise TranslationError("Sarvam API key not configured.")

        sarvam_source = self._resolve_sarvam_source_code(source_code)
        sarvam_target = get_sarvam_code(target_code)
        if not sarvam_target:
            raise TranslationError("Target language is not supported by Sarvam.")

        payload = {
            "input": text,
            "source_language_code": sarvam_source,
            "target_language_code": sarvam_target,
            "speaker_gender": "Male",
            "mode": "formal",
            "model": "mayura:v1",
            "enable_preprocessing": True,
        }
        request_data = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "api-subscription-key": self.sarvam_api_key,
        }
        request = urllib.request.Request(
            self.sarvam_url, data=request_data, headers=headers, method="POST"
        )

        try:
            with urllib.request.urlopen(request, timeout=self.sarvam_timeout) as response:
                body = response.read().decode("utf-8")
                parsed = json.loads(body)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise TranslationError(f"Sarvam HTTP {exc.code}: {body}") from exc
        except urllib.error.URLError as exc:
            raise TranslationError(f"Sarvam network error: {exc.reason}") from exc
        except json.JSONDecodeError as exc:
            raise TranslationError("Sarvam returned invalid JSON.") from exc
        except Exception as exc:
            raise TranslationError(f"Sarvam translation failed: {exc}") from exc

        translated_text = self._extract_translated_text(parsed)
        if not translated_text:
            raise TranslationError("Sarvam response did not include translated text.")
        return translated_text

    @staticmethod
    def _resolve_sarvam_source_code(source_code: str) -> str:
        if source_code in ("auto", "unknown"):
            return "auto"

        sarvam_source = get_sarvam_code(source_code)
        if not sarvam_source:
            raise TranslationError("Source language is not supported by Sarvam.")
        return sarvam_source

    @staticmethod
    def _extract_translated_text(payload: Dict[str, object]) -> str:
        direct_keys = ("translated_text", "translation", "output", "result", "text")
        for key in direct_keys:
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()

        data = payload.get("data")
        if isinstance(data, dict):
            for key in direct_keys:
                value = data.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()

        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    for key in direct_keys:
                        value = item.get(key)
                        if isinstance(value, str) and value.strip():
                            return value.strip()

        return ""
