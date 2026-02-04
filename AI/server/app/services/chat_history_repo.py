from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Protocol

from app.services import llm_chat_history


class ChatHistoryRepository(Protocol):
    def load_recent_by_device(
        self, *, device_id: str, limit: int = 5
    ) -> List[Dict[str, Any]]: ...

    def append_exchange(
        self, user_text: str, ai_text: str, *, device_id: str = "local"
    ) -> None: ...

    def load_all(
        self, *, device_id: Optional[str] = None
    ) -> List[Dict[str, Any]]: ...


@dataclass(frozen=True)
class FileChatHistoryRepository:
    def load_recent_by_device(
        self, *, device_id: str, limit: int = 5
    ) -> List[Dict[str, Any]]:
        return llm_chat_history.load_recent_by_device(
            device_id=device_id, limit=limit
        )

    def append_exchange(
        self, user_text: str, ai_text: str, *, device_id: str = "local"
    ) -> None:
        llm_chat_history.append_exchange(
            user_text, ai_text, device_id=device_id
        )

    def load_all(
        self, *, device_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        return llm_chat_history.load_all(device_id=device_id)
