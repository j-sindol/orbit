import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

_lock = threading.Lock()


def _history_path() -> Path:
    """
    (임시) 대화 히스토리 경로 지정

    Returns:
        Path: 대화 히스토리 파일 경로
    """
    server_root = Path(__file__).resolve().parents[2]
    return server_root / "history" / "chat_history.json"


def load_recent(limit: int = 5) -> List[Dict[str, Any]]:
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

    items: List[Dict[str, Any]] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        user = item.get("user")
        ai = item.get("ai")
        if isinstance(user, str) and isinstance(ai, str):
            payload: Dict[str, Any] = {
                "user": user,
                "ai": ai,
            }
            timestamp = item.get("timestamp")
            if isinstance(timestamp, str):
                payload["timestamp"] = timestamp
            device_id = item.get("device_id")
            if not isinstance(device_id, str) or not device_id:
                legacy_user_id = item.get("user_id")
                device_id = (
                    legacy_user_id
                    if isinstance(legacy_user_id, str)
                    else "local"
                )
            payload["device_id"] = device_id
            items.append(payload)

    return items[-limit:]


def load_recent_by_device(
    *, device_id: str, limit: int = 5
) -> List[Dict[str, Any]]:
    if not device_id:
        return load_recent(limit=limit)

    items = load_recent(limit=10_000)
    filtered: List[Dict[str, Any]] = []
    for item in items:
        item_device_id = item.get("device_id")
        normalized = (
            item_device_id if isinstance(item_device_id, str) else "local"
        )
        if normalized == device_id:
            filtered.append(item)
    return filtered[-limit:]


def load_recent_by_user(
    *, user_id: str, limit: int = 5
) -> List[Dict[str, Any]]:
    return load_recent_by_device(device_id=user_id, limit=limit)


def load_all(*, device_id: Optional[str] = None) -> List[Dict[str, Any]]:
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

    items: List[Dict[str, Any]] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        u = item.get("user")
        a = item.get("ai")
        if not (isinstance(u, str) and isinstance(a, str)):
            continue

        payload: Dict[str, Any] = {
            "user": u,
            "ai": a,
        }
        ts = item.get("timestamp")
        if isinstance(ts, str) and ts:
            payload["timestamp"] = ts

        did = item.get("device_id")
        if not isinstance(did, str) or not did:
            legacy_uid = item.get("user_id")
            did = (
                legacy_uid
                if isinstance(legacy_uid, str) and legacy_uid
                else "local"
            )
        payload["device_id"] = did

        items.append(payload)

    if device_id:
        return [x for x in items if x.get("device_id") == device_id]
    return items


def append_exchange(
    user_text: str, ai_text: str, *, device_id: str = "local"
) -> None:
    """
    (임시) 대화 기록 저장

    Args:
        user_text (str): 사용자 입력
        ai_text (str): AI 응답
    """
    path = _history_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    normalized_ai_text = ai_text if isinstance(ai_text, str) else ""

    print(
        f"[CHAT_HISTORY] append user={user_text[:20]!r} ai={normalized_ai_text[:20]!r} len={len(normalized_ai_text)}"
    )

    timestamp = datetime.now(timezone.utc).isoformat()

    with _lock:
        existing: List[Dict[str, Any]] = []
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    existing = [x for x in data if isinstance(x, dict)]
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                existing = []

        existing.append(
            {
                "user": user_text,
                "ai": normalized_ai_text,
                "timestamp": timestamp,
                "device_id": device_id or "local",
            }
        )

        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(existing, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp.replace(path)
