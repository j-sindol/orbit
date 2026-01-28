import json
import threading
from pathlib import Path
from typing import Dict, List

_lock = threading.Lock()


def _history_path() -> Path:
    """
    (임시) 대화 히스토리 경로 지정

    Returns:
        Path: 대화 히스토리 파일 경로
    """
    server_root = Path(__file__).resolve().parents[2]
    return server_root / "history" / "chat_history.json"


def load_recent(limit: int = 5) -> List[Dict[str, str]]:
    """
    (임시) 대회 히스토리 로드

    Args:
        limit (int, optional): 로드할 대화 히스토리 갯수. Defaults to 5.

    Returns:
        List[Dict[str, str]]: 로드된 대화 히스토리 리스트 ex) [{"user": "user_text", "ai": "ai_text"}, ...]
    """
    path = _history_path()
    if not path.exists():
        return []

    with _lock:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return []

    if not isinstance(data, list):
        return []

    items: List[Dict[str, str]] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        user = item.get("user")
        ai = item.get("ai")
        if isinstance(user, str) and isinstance(ai, str):
            items.append({"user": user, "ai": ai})

    return items[-limit:]


def append_exchange(user_text: str, ai_text: str) -> None:
    """
    (임시) 대화 기록 저장

    Args:
        user_text (str): 사용자 입력
        ai_text (str): AI 응답
    """
    path = _history_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    normalized_ai_text = ai_text
    if isinstance(normalized_ai_text, str):
        stripped = normalized_ai_text.lstrip()
        if stripped and not stripped.startswith("&"):
            normalized_ai_text = "& " + normalized_ai_text

    print(
        f"[CHAT_HISTORY] append user={user_text[:20]!r} ai={normalized_ai_text[:20]!r} len={len(normalized_ai_text)}"
    )

    with _lock:
        existing: List[Dict[str, str]] = []
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    existing = [x for x in data if isinstance(x, dict)]
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                existing = []

        existing.append({"user": user_text, "ai": normalized_ai_text})

        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(existing, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp.replace(path)
