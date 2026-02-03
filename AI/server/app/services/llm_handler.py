from collections.abc import Iterable, Mapping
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

    async def generate_response(
        self,
        text: str,
        system_instruction: Optional[str] = None,
        messages: Optional[
            List[Tuple[Literal["user", "assistant"], str]]
        ] = None,
    ) -> str:
        if self.model is None or not self.model_name:
            return "테스트: 코코의 대답 (LLM 결과)"

        resolved_system_instruction = (
            self.system_instruction
            if system_instruction is None
            else system_instruction
        )

        if messages:
            contents = []
            for role, content in messages:
                mapped_role = "model" if role == "assistant" else role
                contents.append(
                    types.Content(
                        role=mapped_role,
                        parts=[types.Part.from_text(text=content)],
                    )
                )
        else:
            contents = [
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=text)],
                )
            ]

        response = self.model.models.generate_content(
            model=self.model_name,
            config=types.GenerateContentConfig(
                system_instruction=resolved_system_instruction,
                safety_settings=[
                    types.SafetySetting(
                        category=types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                        threshold=types.HarmBlockThreshold.BLOCK_LOW_AND_ABOVE,
                    ),
                ],
            ),
            contents=contents,
        )
        return response.text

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
            yield "테스트: 코코의 대답 (LLM 결과)"
            return

        resolved_system_instruction = (
            self.system_instruction
            if system_instruction is None
            else system_instruction
        )

        if messages:
            contents = []
            for role, content in messages:
                mapped_role = "model" if role == "assistant" else role
                contents.append(
                    types.Content(
                        role=mapped_role,
                        parts=[types.Part.from_text(text=content)],
                    )
                )
        else:
            contents = [
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=text)],
                )
            ]

        config = types.GenerateContentConfig(
            system_instruction=resolved_system_instruction,
            safety_settings=[
                types.SafetySetting(
                    category=types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                    threshold=types.HarmBlockThreshold.BLOCK_LOW_AND_ABOVE,
                ),
            ],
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
                if isinstance(obj, Mapping):
                    return obj.get(key)
                return getattr(obj, key, None)

            def _as_iter(obj: object) -> Optional[Iterable]:
                if obj is None:
                    return None
                if isinstance(obj, (str, bytes, bytearray)):
                    return None
                if isinstance(obj, Mapping):
                    return None
                if isinstance(obj, Iterable):
                    return obj
                return None

            direct = _get(chunk, "text")
            if isinstance(direct, str) and direct:
                return direct

            candidates = _get(chunk, "candidates")
            cand_iter = _as_iter(candidates)
            if cand_iter is not None:
                texts: list[str] = []
                for cand in cand_iter:
                    content = _get(cand, "content")
                    parts = _get(content, "parts")
                    part_iter = _as_iter(parts)
                    if part_iter is None:
                        continue

                    for part in part_iter:
                        if isinstance(part, str) and part:
                            texts.append(part)
                            continue

                        t = _get(part, "text")
                        if isinstance(t, str) and t:
                            texts.append(t)
                return "".join(texts)

            def _deep_text(
                obj: object, *, depth: int, out: list[str], seen: set[int]
            ) -> None:
                if depth <= 0 or obj is None:
                    return
                oid = id(obj)
                if oid in seen:
                    return
                seen.add(oid)

                if isinstance(obj, Mapping):
                    for k, v in obj.items():
                        if k == "text" and isinstance(v, str) and v:
                            out.append(v)
                        else:
                            _deep_text(v, depth=depth - 1, out=out, seen=seen)
                    return

                it = _as_iter(obj)
                if it is not None:
                    for x in it:
                        _deep_text(x, depth=depth - 1, out=out, seen=seen)
                    return

                if hasattr(obj, "model_dump") and callable(
                    getattr(obj, "model_dump")
                ):
                    try:
                        _deep_text(
                            obj.model_dump(),
                            depth=depth - 1,
                            out=out,
                            seen=seen,
                        )
                    except Exception:
                        return
                    return

                if hasattr(obj, "to_dict") and callable(
                    getattr(obj, "to_dict")
                ):
                    try:
                        _deep_text(
                            obj.to_dict(), depth=depth - 1, out=out, seen=seen
                        )
                    except Exception:
                        return
                    return

            deep_out: list[str] = []
            _deep_text(chunk, depth=4, out=deep_out, seen=set())
            if deep_out:
                return "".join(deep_out)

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
                        yield sentence
                    start = end
                i += 1

            buffer = buffer[start:]

        tail = buffer.strip()
        if tail:
            yield tail


llm_service = LLMHandler()
