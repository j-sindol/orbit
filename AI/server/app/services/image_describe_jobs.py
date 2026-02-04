import asyncio
import html
import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
from typing import Dict, Optional
from zoneinfo import ZoneInfo


def _now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .astimezone(ZoneInfo("Asia/Seoul"))
        .isoformat()
    )


@dataclass
class ImageDescribeJob:
    job_id: str
    device_id: str
    s3_url: str
    status: str
    received_at: str
    started_at: Optional[str] = None
    responded_at: Optional[str] = None
    short_result_text: Optional[str] = None
    full_result_text: Optional[str] = None
    error: Optional[str] = None


def _extract_first_json(text: str) -> Optional[Dict[str, str]]:
    m = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not m:
        return None
    chunk = m.group(0)
    try:
        obj = json.loads(chunk)
    except (TypeError, ValueError, json.JSONDecodeError):
        return None
    return obj if isinstance(obj, dict) else None


class ImageDescribeJobStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._jobs: Dict[str, ImageDescribeJob] = {}

    def create(self, *, device_id: str, s3_url: str) -> ImageDescribeJob:
        job_id = str(uuid.uuid4())
        job = ImageDescribeJob(
            job_id=job_id,
            device_id=device_id,
            s3_url=s3_url,
            status="pending",
            received_at=_now_iso(),
        )
        with self._lock:
            self._jobs[job_id] = job
        return job

    def get(self, job_id: str) -> Optional[ImageDescribeJob]:
        with self._lock:
            return self._jobs.get(job_id)

    def update(self, job_id: str, **fields) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            for k, v in fields.items():
                if hasattr(job, k):
                    setattr(job, k, v)


image_describe_job_store = ImageDescribeJobStore()


async def run_image_describe_job(*, job_id: str, llm_service) -> None:
    job = image_describe_job_store.get(job_id)
    if job is None:
        return

    image_describe_job_store.update(
        job_id,
        status="running",
        started_at=_now_iso(),
    )

    prompt = (
        "너는 아이 사진을 보고 그 순간의 상황을 사실 기반으로 서술하는 모델이다.\n"
        "반드시 JSON 한 개만 출력한다. 다른 텍스트/설명/마크다운/코드블록 금지.\n\n"
        "출력 JSON 스키마는 다음을 고정으로 따른다:\n"
        "{\n"
        '  "short_result_text": "한 줄 상황 묘사",\n'
        '  "full_result_text": "상세한 상황 묘사(2~5문장)"\n'
        "}\n\n"
        "규칙:\n"
        "- short_result_text: 1문장(가능하면 40자 내외). 핵심만.\n"
        "- full_result_text: 2~5문장. 아이가 무엇을 하는지/주변 상황/표정·행동에서 합리적으로 추론 가능한 감정 상태를 포함.\n"
        "- 추가 의견/조언/해설 금지.\n"
        "- 추측/과장/인과 단정 금지. 사진만으로 판단 불가하면 '불명'으로 둔다.\n\n"
        "다음 조건 중 하나라도 해당하면 JSON의 두 필드 모두 '해석 불능'으로 채운다:\n"
        "- 사람이 없다\n"
        "- 너무 어둡거나 흐려서 인식 자체가 불가능하다\n"
        "- 아이의 사진이 아니다\n\n"
        "위험한 상황(넘어짐/울음/피/위험한 물건/위험한 자세/화재 등)이 감지되면,\n"
        "short_result_text와 full_result_text의 맨 앞에 동일하게 '[위험] '을 붙인다.\n"
    )

    try:
        result = await llm_service.generate_response_with_image_uri(
            prompt=prompt,
            image_uri=job.s3_url,
        )
        raw_text = result if isinstance(result, str) else ""
        raw_text = html.unescape(raw_text).strip()
        if not raw_text:
            raise RuntimeError("empty_response")

        parsed = _extract_first_json(raw_text)
        if parsed is None:
            raise RuntimeError("invalid_json_response")

        short_text = parsed.get("short_result_text")
        full_text = parsed.get("full_result_text")
        if not isinstance(short_text, str) or not short_text.strip():
            raise RuntimeError("missing_short_result_text")
        if not isinstance(full_text, str) or not full_text.strip():
            raise RuntimeError("missing_full_result_text")

        short_text = short_text.strip().replace("\n", " ")
        full_text = full_text.strip()

        image_describe_job_store.update(
            job_id,
            status="succeeded",
            short_result_text=short_text,
            full_result_text=full_text,
            responded_at=_now_iso(),
        )
    except Exception as e:
        image_describe_job_store.update(
            job_id,
            status="failed",
            error=str(e),
            responded_at=_now_iso(),
        )


def schedule_image_describe_job(*, job_id: str, llm_service) -> None:
    asyncio.create_task(
        run_image_describe_job(job_id=job_id, llm_service=llm_service)
    )
