from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    user_id: str
    request_id: str
    # Base64로 인코딩된 오디오 데이터 (긴 문자열이므로 예시 생략)
    audio_data: str = Field(
        ..., description="Base64 encoded audio string from user"
    )


class ChatResponse(BaseModel):
    request_id: str
    user_text: str
    ai_text: str
    # Base64로 인코딩된 오디오 데이터
    audio_data: str = Field(
        ..., description="Base64 encoded audio string from TTS"
    )


class DailyReportRequest(BaseModel):
    user_id: str
    request_id: str
    date: str = Field(..., description="Report date (e.g., 2026-01-26)")
    log_data: Any = Field(
        ..., description="Conversation logs/metadata as JSON"
    )


class DailyReportResponse(BaseModel):
    request_id: str
    user_id: str
    date: str
    report_text: str
