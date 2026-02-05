from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Any, AsyncGenerator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

# 모델 경로 달라질 예정 > 실제 AI 분석 결과 저장되는 모델로 변경 필요
from app.domains.telemetry.model import AiImgResult

# 실제 데이터 들어오면 지울 코드 GGUGGU
from app.domains.sse.schema import MockImageCreateRequest

# SSE 이벤트 종류
SSE_EVENT_TIMELINE_IMAGE = "IMAGE"

# SSE 설정
SSE_HEARTBEAT_SECONDS = 15
SSE_QUEUE_MAXSIZE = 1000

# 연결된 클라이언트 관리 (device_id 기준)
connection_registry: dict[int, set[asyncio.Queue[dict[str, Any]]]] = {}
connection_registry_lock = asyncio.Lock()  # 데이터 일관성을 위해 락 사용


async def register_connection(device_id: int) -> asyncio.Queue[dict[str, Any]]:
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=SSE_QUEUE_MAXSIZE)
    async with connection_registry_lock:
        queues = connection_registry.setdefault(device_id, set())
        queues.add(queue)
    return queue


async def unregister_connection(
    device_id: int,
    queue: asyncio.Queue[dict[str, Any]],
) -> None:
    async with connection_registry_lock:
        queues = connection_registry.get(device_id)
        if not queues:
            return
        queues.discard(queue)
        if not queues:
            connection_registry.pop(device_id, None)


async def notify_device(
    device_id: int,
    *,
    event: str,
    data: dict[str, Any],
) -> int:
    async with connection_registry_lock:
        queues = list(connection_registry.get(device_id, set()))

    for queue in queues:
        # No coalescing: 모든 메시지와 순서를 보장
        await queue.put({"event": event, "data": data})

    return len(queues)


async def sse_event_generator(
    request: Request,
    *,
    device_id: int,
    queue: asyncio.Queue[dict[str, Any]],
) -> AsyncGenerator[str, None]:
    try:
        while True:
            if await request.is_disconnected():
                break

            try:
                message = await asyncio.wait_for(
                    queue.get(),
                    timeout=SSE_HEARTBEAT_SECONDS,
                )
                event = str(message.get("event", "message"))
                data = message.get("data", {})
                yield encode_sse(event=event, data=data)
            except asyncio.TimeoutError:
                yield ": heartbeat\n\n"
    finally:
        await unregister_connection(device_id, queue)


def encode_sse(*, event: str, data: dict[str, Any]) -> str:
    encoded = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    return f"event: {event}\ndata: {encoded}\n\n"


# 실제 데이터 들어오면 지울 코드 GGUGGU
async def create_mock_image_result(
    db: AsyncSession,
    *,
    device_id: int,
    payload: MockImageCreateRequest,
) -> AiImgResult:
    started_at = payload.started_at or datetime.now(timezone.utc).isoformat()
    ai_response = {
        "short_result_text": payload.short_result_text,
        "started_at": started_at,
        "mock": True,
    }
    row = AiImgResult(
        device_id=device_id,
        source_event_log_id=payload.source_event_log_id,
        input_payload=payload.input_payload or {"mock": True},
        ai_response=ai_response,
    )
    db.add(row)
    await db.flush()
    return row


# 이미지 AI 분석 결과 저장되면 실행
async def notify_timeline_image(
    *,
    device_id: int,
    result: AiImgResult,
) -> bool:
    ai_response = result.ai_response or {}

    short_text = ai_response.get("short_result_text")
    started_at = ai_response.get("started_at")

    if not (
        isinstance(short_text, str)
        and (short_text := short_text.strip())
        and isinstance(started_at, str)
    ):
        return False

    normalized_started_at = started_at.replace("Z", "+00:00")
    try:
        datetime.fromisoformat(normalized_started_at)
    except ValueError:
        return False

    data = {
        "id": int(result.id),
        "created_at": started_at,
        "short_result_text": short_text,
    }

    await notify_device(
        device_id,
        event=SSE_EVENT_TIMELINE_IMAGE,
        data=data,
    )
    return True
