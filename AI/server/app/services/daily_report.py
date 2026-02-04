from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.services.llm_handler import LLMHandler


def _history_path() -> Path:
    server_root = Path(__file__).resolve().parents[2]
    return server_root / "history" / "chat_history.json"


def load_chat_history() -> List[Dict[str, str]]:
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
        user = item.get("user")
        ai = item.get("ai")
        if isinstance(user, str) and isinstance(ai, str):
            items.append({"user": user, "ai": ai})
    return items


def _extract_chat_history_from_log_data(log_data: Any) -> List[Dict[str, str]]:
    if not isinstance(log_data, dict):
        return []
    chat_history = log_data.get("chat_history")
    if not isinstance(chat_history, list):
        return []

    items: List[Dict[str, str]] = []
    for item in chat_history:
        if not isinstance(item, dict):
            continue
        user = item.get("user")
        ai = item.get("ai")
        if isinstance(user, str) and isinstance(ai, str):
            items.append({"user": user, "ai": ai})
    return items


def _extract_image_captions_from_log_data(
    log_data: Any,
) -> List[Dict[str, str]]:
    if not isinstance(log_data, dict):
        return []
    image_caption = log_data.get("image_caption")
    if not isinstance(image_caption, list):
        return []

    items: List[Dict[str, str]] = []
    for item in image_caption:
        if not isinstance(item, dict):
            continue
        full_text = item.get("full_text")
        if isinstance(full_text, str) and full_text.strip():
            items.append({"full_text": full_text.strip()})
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


def _build_image_caption_text(
    captions: List[Dict[str, str]],
    *,
    max_items: int = 20,
    max_chars: int = 3000,
) -> str:
    if not captions:
        return ""

    selected = captions[-max_items:]
    lines: List[str] = []
    for item in selected:
        full_text = item.get("full_text", "")
        if full_text:
            lines.append(f"- {full_text}")
    text = "\n".join(lines).strip()
    if len(text) <= max_chars:
        return text
    return text[-max_chars:]


def _build_daily_report_prompt(
    *, user_id: str, date: str, conversation_text: str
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
        f"메타정보: user_id={user_id}, date={date}\n\n"
        "대화 기록:\n"
        f"{conversation_text}\n"
    )


async def generate_daily_report_text(
    *,
    user_id: str,
    date: str,
    llm_service: LLMHandler,
    log_data: Optional[Any] = None,
) -> str:
    history = (
        _extract_chat_history_from_log_data(log_data)
        if log_data is not None
        else []
    )
    if not history:
        history = load_chat_history()
    conversation_text = _build_conversation_text(history)
    if not conversation_text:
        return "대화 기록이 없어 일일 리포트를 생성할 수 없습니다."

    captions = (
        _extract_image_captions_from_log_data(log_data)
        if log_data is not None
        else []
    )
    captions_text = _build_image_caption_text(captions)

    prompt = _build_daily_report_prompt(
        user_id=user_id,
        date=date,
        conversation_text=conversation_text,
    )
    if captions_text:
        prompt = (
            prompt.strip() + "\n\n" + "이미지 캡션:\n" + captions_text + "\n"
        )

    report_text = await llm_service.generate_response(prompt)
    if isinstance(report_text, str) and report_text.strip():
        return report_text.strip()

    return "일일 리포트 생성에 실패했습니다."
