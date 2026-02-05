import asyncio
import mimetypes
import re
import urllib.request
from typing import Iterator, List, Literal, Optional, Tuple

from google import genai
from google.genai import types


class LLMHandler:
    def __init__(
        self,
        model_name: Optional[str] = None,
        base_url: Optional[str] = None,
        system_instruction: str = "",
    ):
        self.model_name = model_name
        self.base_url = base_url
        self.system_instruction = system_instruction
        self.model = None

    def configure(
        self,
        *,
        api_key: str,
        llm_model_name: str,
        base_url: str,
        system_instruction: str = "",
    ) -> None:
        self.model_name = llm_model_name
        self.base_url = base_url
        self.system_instruction = system_instruction
        self.model = genai.Client(
            api_key=api_key,
            http_options={"base_url": self.base_url},
        )

    def _resolve_system_instruction(
        self, system_instruction: Optional[str]
    ) -> str:
        return (
            self.system_instruction
            if system_instruction is None
            else system_instruction
        )

    def _build_contents(
        self,
        *,
        text: str,
        messages: Optional[List[Tuple[Literal["user", "assistant"], str]]],
    ) -> List[types.Content]:
        if messages:
            contents: List[types.Content] = []
            for role, content in messages:
                mapped_role = "model" if role == "assistant" else role
                contents.append(
                    types.Content(
                        role=mapped_role,
                        parts=[types.Part.from_text(text=content)],
                    )
                )
            return contents

        return [
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=text)],
            )
        ]

    def _build_config(
        self, *, system_instruction: str
    ) -> types.GenerateContentConfig:
        return types.GenerateContentConfig(
            system_instruction=system_instruction,
            safety_settings=[
                types.SafetySetting(
                    category=types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                    threshold=types.HarmBlockThreshold.BLOCK_LOW_AND_ABOVE,
                ),
            ],
        )

    def strip_emojis(self, text: str) -> str:
        if not isinstance(text, str) or not text:
            return ""

        # Remove common emoji unicode ranges + joiners/modifiers.
        # Note: python stdlib `re` does not support \p{Extended_Pictographic}.
        emoji_re = re.compile(
            "["
            "\U0001f1e6-\U0001f1ff"  # flags
            "\U0001f300-\U0001f5ff"  # symbols & pictographs
            "\U0001f600-\U0001f64f"  # emoticons
            "\U0001f680-\U0001f6ff"  # transport & map
            "\U0001f700-\U0001f77f"  # alchemical
            "\U0001f780-\U0001f7ff"  # geometric extended
            "\U0001f800-\U0001f8ff"  # arrows supplemental
            "\U0001f900-\U0001f9ff"  # supplemental symbols and pictographs
            "\U0001fa00-\U0001fa6f"  # chess etc.
            "\U0001fa70-\U0001faff"  # symbols and pictographs extended-A
            "\U00002600-\U000026ff"  # misc symbols
            "\U00002700-\U000027bf"  # dingbats
            "]+",
            flags=re.UNICODE,
        )
        cleaned = emoji_re.sub("", text)
        cleaned = re.sub("[\u200d\ufe0f]", "", cleaned)  # ZWJ, VS16
        cleaned = re.sub("[\U0001f3fb-\U0001f3ff]", "", cleaned)  # skin tone
        return cleaned

    async def generate_response(
        self,
        text: str,
        system_instruction: Optional[str] = None,
        messages: Optional[
            List[Tuple[Literal["user", "assistant"], str]]
        ] = None,
    ) -> str:
        if self.model is None or not self.model_name:
            return self.strip_emojis("테스트: 코코의 대답 (LLM 결과)")

        resolved_system_instruction = self._resolve_system_instruction(
            system_instruction
        )
        contents = self._build_contents(text=text, messages=messages)

        response = self.model.models.generate_content(
            model=self.model_name,
            config=self._build_config(
                system_instruction=resolved_system_instruction
            ),
            contents=contents,
        )
        return self.strip_emojis(response.text)

    async def generate_response_with_image_uri(
        self,
        *,
        prompt: str,
        image_uri: str,
        system_instruction: Optional[str] = None,
    ) -> str:
        if self.model is None or not self.model_name:
            return self.strip_emojis("테스트: 이미지 설명 결과 (LLM 결과)")

        resolved_system_instruction = self._resolve_system_instruction(
            system_instruction
        )

        mime_type, _ = mimetypes.guess_type(image_uri)
        if not mime_type:
            mime_type = "image/jpeg"

        image_part = None
        if hasattr(types.Part, "from_uri") and callable(
            getattr(types.Part, "from_uri")
        ):
            try:
                image_part = types.Part.from_uri(
                    uri=image_uri, mime_type=mime_type
                )
            except Exception:
                image_part = None

        if image_part is None:

            def _download() -> bytes:
                with urllib.request.urlopen(image_uri, timeout=15) as resp:
                    return resp.read()

            data = await asyncio.to_thread(_download)
            image_part = types.Part.from_bytes(data=data, mime_type=mime_type)

        contents = [
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(text=prompt),
                    image_part,
                ],
            )
        ]

        response = self.model.models.generate_content(
            model=self.model_name,
            config=self._build_config(
                system_instruction=resolved_system_instruction
            ),
            contents=contents,
        )
        return self.strip_emojis(response.text)

    async def embed_text(
        self,
        text: str,
        *,
        embedding_model: str = "gemini-embedding-001",
    ) -> List[float]:
        if self.model is None:
            raise RuntimeError("LLM client is not initialized")

        response = self.model.models.embed_content(
            model=embedding_model,
            contents=text,
        )

        embedding = getattr(response, "embedding", None)
        values = getattr(embedding, "values", None)
        if not isinstance(values, list) or not values:
            raise RuntimeError("Empty embedding")

        return [float(x) for x in values]

    def generate_response_stream(
        self,
        text: str,
        system_instruction: Optional[str] = None,
        messages: Optional[
            List[Tuple[Literal["user", "assistant"], str]]
        ] = None,
    ) -> Iterator[str]:
        if self.model is None or not self.model_name:
            yield self.strip_emojis("테스트: 코코의 대답 (LLM 결과)")
            return

        resolved_system_instruction = self._resolve_system_instruction(
            system_instruction
        )
        contents = self._build_contents(text=text, messages=messages)
        config = self._build_config(
            system_instruction=resolved_system_instruction
        )

        # Prefer streaming API if available in current google-genai version.
        if hasattr(self.model.models, "generate_content_stream"):
            stream = self.model.models.generate_content_stream(
                model=self.model_name,
                config=config,
                contents=contents,
            )
            chunks = stream
        else:
            response = self.model.models.generate_content(
                model=self.model_name,
                config=config,
                contents=contents,
            )
            chunks = [response]

        def _extract_text(chunk: object) -> str:
            def _get(obj: object, key: str) -> object:
                if isinstance(obj, dict):
                    return obj.get(key)
                return getattr(obj, key, None)

            direct = _get(chunk, "text")
            if isinstance(direct, str) and direct:
                return direct

            candidates = _get(chunk, "candidates")
            if isinstance(candidates, list):
                texts: list[str] = []
                for cand in candidates:
                    content = _get(cand, "content")
                    parts = _get(content, "parts")
                    if not isinstance(parts, list):
                        continue
                    for part in parts:
                        t = _get(part, "text")
                        if isinstance(t, str) and t:
                            texts.append(t)
                return "".join(texts)

            return ""

        buffer = ""
        sentence_end = {".", "?", "!", "\n", "。", "？", "！"}

        # Track already-seen full text to support both streaming styles:
        # - delta chunks ("newly generated text")
        # - cumulative chunks ("full text so far")
        seen_text = ""
        for chunk in chunks:
            piece = _extract_text(chunk)
            if not piece:
                continue

            # If the API returns cumulative text, it will be prefixed by what we
            # already saw. Otherwise, treat as delta.
            if seen_text and piece.startswith(seen_text):
                delta = piece[len(seen_text) :]
                seen_text = piece
            else:
                delta = piece
                seen_text += piece

            if not delta:
                continue

            buffer += delta

            start = 0
            i = 0
            while i < len(buffer):
                if buffer[i] in sentence_end:
                    end = i + 1
                    sentence = buffer[start:end].strip()
                    if sentence:
                        yield self.strip_emojis(sentence)
                    start = end
                i += 1

            buffer = buffer[start:]

        tail = buffer.strip()
        if tail:
            yield self.strip_emojis(tail)


llm_service = LLMHandler()
