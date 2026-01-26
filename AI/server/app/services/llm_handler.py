from google import genai


class LLMHandler:
    def __init__(self):
        # genai.configure(...)
        pass

    async def generate_response(self, text: str) -> str:
        # TODO: Gemini API 호출 구현
        return "테스트: 코코의 대답 (LLM 결과)"


llm_service = LLMHandler()
