from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.services.llm_handler import LLMHandler


def _history_path() -> Path:
    server_root = Path(__file__).resolve().parents[2]
    return server_root / "history" / "chat_history.json"


def load_chat_history(
    *, device_id: Optional[str] = None
) -> List[Dict[str, str]]:
    path = _history_path()
    if not path.exists():
        return []

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return []

    if not isinstance(raw, list):
        return []

    items: List[Dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        if isinstance(device_id, str) and device_id:
            stored_device_id = item.get("device_id")
            if not isinstance(stored_device_id, str) or not stored_device_id:
                stored_device_id = item.get("user_id")
            normalized = (
                stored_device_id
                if isinstance(stored_device_id, str)
                else "local"
            )
            if normalized != device_id:
                continue
        user = item.get("user")
        ai = item.get("ai")
        if isinstance(user, str) and isinstance(ai, str):
            items.append(
                {
                    "user": user.strip(),
                    "ai": ai.strip(),
                }
            )
    return items


def _build_conversation_text(
    history: List[Dict[str, str]],
    *,
    max_pairs: int = 40,
    max_chars: int = 6000,
) -> str:
    if not history:
        return ""

    selected = history[-max_pairs:]
    lines: List[str] = []
    for item in selected:
        user = item.get("user", "")
        ai = item.get("ai", "")
        if user:
            lines.append(f"아이: {user}")
        if ai:
            lines.append(f"AI: {ai}")

    text = "\n".join(lines).strip()
    if len(text) <= max_chars:
        return text

    return text[-max_chars:]


def _build_daily_report_prompt(
    *, device_id: str, date: str, conversation_text: str
) -> str:
    return (
        "너는 부모에게 전달할 '아이 일일 리포트' 작성 도우미다.\n"
        "다음은 오늘 아이와 AI의 대화 기록이다. 이 기록만을 근거로 부모용 리포트를 작성해라.\n\n"
        "요구사항:\n"
        "- 부모가 빠르게 파악할 수 있도록 섹션형으로 작성\n"
        "- 과장/추측은 금지, 대화에 근거가 없으면 '대화에서 확인되지 않음'이라고 쓸 것\n"
        "- 아이에게 직접 말하듯이 쓰지 말고, 부모에게 전달하는 톤으로 작성\n\n"
        "출력 형식(그대로 지켜라):\n"
        "[오늘의 한 줄 요약]\n"
        "...\n\n"
        "[오늘의 놀이/대화 요약]\n"
        "- ...\n\n"
        "[아이의 감정/안정 상태]\n"
        "- ...\n\n"
        "[관심사/선호/키워드]\n"
        "- ...\n\n"
        "[부모를 위한 대화 제안]\n"
        "- ...\n\n"
        f"메타정보: device_id={device_id}, date={date}\n\n"
        "대화 기록:\n"
        f"{conversation_text}\n"
    )


async def generate_daily_report_text(
    *,
    device_id: str,
    date: str,
    llm_service: LLMHandler,
    log_data: Optional[Any] = None,
) -> str:
    del log_data
    history = load_chat_history(device_id=device_id)
    conversation_text = _build_conversation_text(history)
    if not conversation_text:
        return "대화 기록이 없어 일일 리포트를 생성할 수 없습니다."

    prompt = _build_daily_report_prompt(
        device_id=device_id,
        date=date,
        conversation_text=conversation_text,
    )

    report_text = await llm_service.generate_response(prompt)
    if isinstance(report_text, str) and report_text.strip():
        return report_text.strip()

    return "일일 리포트 생성에 실패했습니다."
