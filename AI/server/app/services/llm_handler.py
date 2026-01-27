from typing import List, Literal, Optional, Tuple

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
            # contents=[
            #     types.Part.from_text(text=text),
            # ],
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


llm_service = LLMHandler()
