"""Pydantic request/response schemas for the AI server API."""

from typing import Any, List, Optional

from pydantic import BaseModel, Field


# (임시) 오디오 요청 스키마
class ChatRequest(BaseModel):
    """Audio chat request schema."""

    user_id: str
    # Base64로 인코딩된 오디오 데이터 (긴 문자열이므로 예시 생략)
    audio_data: str = Field(
        ..., description="Base64 encoded audio string from user"
    )


# (임시) 답변 반환 스키마
class ChatResponse(BaseModel):
    """Audio chat response schema."""

    received_at: str
    responded_at: str
    user_text: str
    ai_text: str
    # Base64로 인코딩된 오디오 데이터
    audio_data: str = Field(
        ..., description="Base64 encoded audio string from TTS"
    )


# (임시) 멀티턴 테스트용 텍스트 요청 스키마
class HistoryPair(BaseModel):
    """Text chat history pair."""

    user: str
    ai: str


class TextChatRequest(BaseModel):
    """Text chat request schema."""

    device_id: str
    user_text: str
    history: Optional[List[HistoryPair]] = None


# (임시) 멀티턴 테스트용 텍스트 반환 스키마
class TextChatResponse(BaseModel):
    """Text chat response schema."""

    received_at: str
    responded_at: str
    user_text: str
    ai_text: str


# (임시) 데일리 리포트 요청 스키마
class DailyReportRequest(BaseModel):
    """Daily report request schema."""

    user_id: str
    date: str = Field(..., description="Report date (e.g., 2026-01-26)")
    log_data: Any = Field(
        ..., description="Conversation logs/metadata as JSON"
    )


# (임시) 데일리 리포트 반환 스키마
class DailyReportResponse(BaseModel):
    """Daily report response schema."""

    received_at: str
    responded_at: str
    user_id: str
    date: str
    report_text: str


class TTSRequest(BaseModel):
    """TTS request schema."""

    text: str

    voice_id: Optional[str] = None
    reference_id: Optional[str] = None
    reference_audio_data: Optional[str] = Field(
        None, description="Base64 encoded audio string used as reference"
    )
    reference_text: Optional[str] = None

    temperature: Optional[float] = None
    top_p: Optional[float] = None
    repetition_penalty: Optional[float] = None
    seed: Optional[int] = None

    speed: Optional[float] = None
    volume: Optional[float] = None

    format: str = Field("wav", description="Audio format: wav (default)")


class TTSResponse(BaseModel):
    """TTS response schema."""

    received_at: str
    responded_at: str
    audio_data: str = Field(..., description="Base64 encoded audio string")
    mime_type: str = "audio/wav"
    sample_rate: Optional[int] = None
    engine: Optional[str] = None


class ImageDescribeRequest(BaseModel):
    """Image describe request schema."""

    device_id: str
    s3_url: str


class ImageDescribeStartResponse(BaseModel):
    """Image describe start response schema."""

    job_id: str
    status: str
    received_at: str


class ImageDescribeJobResponse(BaseModel):
    """Image describe job response schema."""

    job_id: str
    status: str
    received_at: str
    started_at: Optional[str] = None
    responded_at: Optional[str] = None
    short_result_text: Optional[str] = None
    full_result_text: Optional[str] = None
    result_text: Optional[str] = None
    error: Optional[str] = None
