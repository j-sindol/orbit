from __future__ import annotations

import json
import math
import random
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Dict, List, Optional

import chromadb
from app.services.llm_chat_history import load_all
from app.services.llm_handler import LLMHandler

_EMOTION_LABELS = ("행복", "슬픔", "평온", "화남", "지침")


def _server_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _cache_root() -> Path:
    return _server_root() / ".cache"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _stable_fallback_embedding(text: str, *, dim: int = 768) -> List[float]:
    seed = int.from_bytes(sha256(text.encode("utf-8")).digest()[:8], "big")
    rng = random.Random(seed)
    vec = [rng.uniform(-1.0, 1.0) for _ in range(dim)]
    norm = math.sqrt(sum(x * x for x in vec))
    if norm <= 0:
        return vec
    return [x / norm for x in vec]


def _extract_first_json(text: str) -> Optional[Dict[str, Any]]:
    m = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not m:
        return None
    chunk = m.group(0)
    try:
        obj = json.loads(chunk)
    except Exception:
        return None
    return obj if isinstance(obj, dict) else None


@dataclass
class RetrievedMemory:
    text: str
    distance: float
    metadata: Dict[str, Any]

    @property
    def similarity(self) -> float:
        return 1.0 - float(self.distance)


class LongTermMemoryService:
    def __init__(
        self,
        *,
        persist_dir: Optional[Path] = None,
        collection_name: str = "long_term_memory",
    ) -> None:
        self.persist_dir = (
            persist_dir
            if persist_dir is not None
            else (_cache_root() / "chroma")
        )
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(self.persist_dir))
        self.collection = self.client.get_or_create_collection(
            name=collection_name, metadata={"hnsw:space": "cosine"}
        )
        self.state_path = _cache_root() / "memory_state.json"
        self.state_path.parent.mkdir(parents=True, exist_ok=True)

    def _load_state(self) -> Dict[str, Any]:
        if not self.state_path.exists():
            return {}
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
        except Exception:
            return {}
        return data if isinstance(data, dict) else {}

    def _save_state(self, state: Dict[str, Any]) -> None:
        tmp = self.state_path.with_suffix(self.state_path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        tmp.replace(self.state_path)

    async def embed_text(
        self, llm_service: LLMHandler, text: str
    ) -> List[float]:
        if hasattr(llm_service, "embed_text"):
            try:
                vec = await llm_service.embed_text(text)
                if (
                    isinstance(vec, list)
                    and vec
                    and all(isinstance(x, (int, float)) for x in vec)
                ):
                    return [float(x) for x in vec]
            except Exception:
                pass
        return _stable_fallback_embedding(text)

    async def rewrite_query(
        self, llm_service: LLMHandler, user_text: str
    ) -> str:
        prompt = (
            "너는 벡터DB 검색용 쿼리 재작성기다.\n"
            "입력 문장을 보고 검색에 유리한 짧은 키워드/구문으로 바꿔라.\n"
            "반드시 한 줄로만 출력하고, 따옴표/불필요한 설명은 금지한다.\n\n"
            f"입력: {user_text}\n"
            "출력:"
        )
        try:
            out = await llm_service.generate_response(prompt)
        except Exception:
            return user_text
        if isinstance(out, str) and out.strip():
            return out.strip().replace("\n", " ")[:300]
        return user_text

    async def retrieve(
        self,
        *,
        device_id: str,
        query_text: str,
        llm_service: LLMHandler,
        top_k: int = 3,
        threshold: float = 0.7,
    ) -> List[RetrievedMemory]:
        rewritten = await self.rewrite_query(llm_service, query_text)
        q_emb = await self.embed_text(llm_service, rewritten)

        where_primary = {"device_id": device_id}
        where_legacy = {"user_id": device_id}
        try:
            result = self.collection.query(
                query_embeddings=[q_emb],
                n_results=max(1, int(top_k)),
                where=where_primary,
                include=["documents", "metadatas", "distances"],
            )
        except Exception:
            return []

        docs = (result.get("documents") or [[]])[0]
        if not docs:
            try:
                result = self.collection.query(
                    query_embeddings=[q_emb],
                    n_results=max(1, int(top_k)),
                    where=where_legacy,
                    include=["documents", "metadatas", "distances"],
                )
            except Exception:
                return []

        docs = (result.get("documents") or [[]])[0]
        metas = (result.get("metadatas") or [[]])[0]
        dists = (result.get("distances") or [[]])[0]

        out: List[RetrievedMemory] = []
        max_distance = 1.0 - float(threshold)
        for doc, meta, dist in zip(docs, metas, dists):
            if not isinstance(doc, str) or not doc.strip():
                continue
            if not isinstance(dist, (int, float)):
                continue
            if float(dist) > max_distance:
                continue
            out.append(
                RetrievedMemory(
                    text=doc.strip(),
                    distance=float(dist),
                    metadata=meta if isinstance(meta, dict) else {},
                )
            )
        return out

    def format_memories(self, memories: List[RetrievedMemory]) -> str:
        if not memories:
            return ""
        lines: List[str] = []
        lines.append("[장기기억]")
        for idx, mem in enumerate(memories, start=1):
            ts = mem.metadata.get("timestamp")
            emo = mem.metadata.get("user_emotion")
            topics = mem.metadata.get("topics")
            header_bits: List[str] = []
            if isinstance(ts, str) and ts:
                header_bits.append(f"time={ts}")
            if isinstance(emo, str) and emo:
                header_bits.append(f"emotion={emo}")
            if isinstance(topics, str) and topics:
                header_bits.append(f"topics={topics}")
            header = (
                (" (" + ", ".join(header_bits) + ")") if header_bits else ""
            )
            lines.append(f"- Memory {idx}{header}: {mem.text}")
        return "\n".join(lines).strip()

    async def maybe_summarize_and_store(
        self,
        *,
        device_id: str,
        llm_service: LLMHandler,
        chunk_exchanges: int = 5,
    ) -> None:
        history = load_all(device_id=device_id)
        if not history:
            return

        state = self._load_state()
        user_state = state.get(device_id)
        if not isinstance(user_state, dict):
            user_state = {}

        last_count = user_state.get("last_summarized_exchange_count")
        if not isinstance(last_count, int) or last_count < 0:
            last_count = 0

        total = len(history)
        if total - last_count < chunk_exchanges:
            return

        start = last_count
        end = min(total, last_count + chunk_exchanges)
        chunk = history[start:end]
        if not chunk:
            return

        conversation_lines: List[str] = []
        for item in chunk:
            u = item.get("user")
            a = item.get("ai")
            if isinstance(u, str) and u.strip():
                conversation_lines.append(f"아이: {u.strip()}")
            if isinstance(a, str) and a.strip():
                conversation_lines.append(f"AI: {a.strip()}")
        conversation_text = "\n".join(conversation_lines).strip()
        if not conversation_text:
            return

        prompt = (
            "너는 대화 로그를 '장기 기억용 사실 정보'로 변환하는 도우미다.\n"
            "아래 대화를 근거로, 장기기억에 저장할 요약을 만든다.\n"
            "추측/과장/인과 단정 금지. 대화에서 확인되지 않으면 '불명'으로 둔다.\n\n"
            "반드시 JSON만 출력하라.\n"
            "키는 summary, topics, user_emotion 이다.\n"
            "- summary: 문자열, 다음 섹션을 포함하는 텍스트로 작성: Facts, Preferences, Constraints, Open questions, Notable events\n"
            "- topics: 문자열 배열(최대 5개)\n"
            "- user_emotion: 다음 라벨 중 하나: 행복, 슬픔, 평온, 화남, 지침\n\n"
            f"대화:\n{conversation_text}\n"
        )

        raw = await llm_service.generate_response(prompt)
        parsed = _extract_first_json(raw if isinstance(raw, str) else "")

        summary_text = ""
        topics: List[str] = []
        emotion = "평온"

        if parsed is not None:
            s = parsed.get("summary")
            if isinstance(s, str):
                summary_text = s.strip()

            t = parsed.get("topics")
            if isinstance(t, list):
                topics = [
                    x.strip() for x in t if isinstance(x, str) and x.strip()
                ][:5]

            e = parsed.get("user_emotion")
            if isinstance(e, str) and e.strip() in _EMOTION_LABELS:
                emotion = e.strip()

        if not summary_text:
            if isinstance(raw, str) and raw.strip():
                summary_text = raw.strip()
            else:
                return

        emb = await self.embed_text(llm_service, summary_text)
        memory_id = f"{device_id}:{start}:{end}:{sha256(summary_text.encode('utf-8')).hexdigest()[:12]}"

        metadata: Dict[str, Any] = {
            "timestamp": _now_iso(),
            "device_id": device_id,
            "user_id": device_id,
            "topics": ",".join(topics),
            "source": "chat_summary",
            "turn_start": int(start),
            "turn_end": int(end - 1),
            "user_emotion": emotion,
        }

        try:
            self.collection.add(
                ids=[memory_id],
                documents=[summary_text],
                embeddings=[emb],
                metadatas=[metadata],
            )
        except Exception:
            return

        user_state["last_summarized_exchange_count"] = int(end)
        state[device_id] = user_state
        self._save_state(state)

    async def build_system_instruction(
        self,
        *,
        base_system_instruction: str,
        device_id: str,
        user_text: str,
        llm_service: LLMHandler,
    ) -> str:
        memories = await self.retrieve(
            device_id=device_id,
            query_text=user_text,
            llm_service=llm_service,
        )
        block = self.format_memories(memories)
        if not block:
            return base_system_instruction
        return (base_system_instruction.strip() + "\n\n" + block).strip()


memory_service = LongTermMemoryService()
