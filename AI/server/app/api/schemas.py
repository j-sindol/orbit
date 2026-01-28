from typing import Any

from pydantic import BaseModel, Field


# (임시) 오디오 요청 스키마
class ChatRequest(BaseModel):
    user_id: str
    request_id: str
    # Base64로 인코딩된 오디오 데이터 (긴 문자열이므로 예시 생략)
    audio_data: str = Field(
        ..., description="Base64 encoded audio string from user"
    )


# (임시) 답변 반환 스키마
class ChatResponse(BaseModel):
    request_id: str
    user_text: str
    ai_text: str
    # Base64로 인코딩된 오디오 데이터
    audio_data: str = Field(
        ..., description="Base64 encoded audio string from TTS"
    )


# (임시) 멀티턴 테스트용 텍스트 요청 스키마
class TextChatRequest(BaseModel):
    request_id: str
    user_text: str


# (임시) 멀티턴 테스트용 텍스트 반환 스키마
class TextChatResponse(BaseModel):
    request_id: str
    user_text: str
    ai_text: str


# (임시) 데일리 리포트 요청 스키마
class DailyReportRequest(BaseModel):
    user_id: str
    request_id: str
    date: str = Field(..., description="Report date (e.g., 2026-01-26)")
    log_data: Any = Field(
        ..., description="Conversation logs/metadata as JSON"
    )


# (임시) 데일리 리포트 반환 스키마
class DailyReportResponse(BaseModel):
    request_id: str
    user_id: str
    date: str
    report_text: str
