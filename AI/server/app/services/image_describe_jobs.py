import asyncio
import html
import logging
import uuid
from dataclasses import dataclass
from threading import Lock
from typing import Dict, Optional

from app.utils.datetime_utils import now_iso_kst
from app.utils.json_utils import extract_first_json_object

logger = logging.getLogger(__name__)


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
    result_text: Optional[str] = None
    error: Optional[str] = None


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
            received_at=now_iso_kst(),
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
                logger.warning(
                    "ImageDescribeJobStore.update job not found job_id=%s fields=%s",
                    job_id,
                    sorted(fields.keys()),
                )
                return
            for k, v in fields.items():
                if hasattr(job, k):
                    setattr(job, k, v)
                else:
                    logger.warning(
                        "ImageDescribeJobStore.update unknown field=%s job_id=%s",
                        k,
                        job_id,
                    )


image_describe_job_store = ImageDescribeJobStore()


def _parse_describe_result(raw: str) -> tuple[str, str]:
    parsed = extract_first_json_object(raw)
    short_text: Optional[str] = None
    full_text: Optional[str] = None
    if parsed is not None:
        s = parsed.get("short_result_text")
        f = parsed.get("full_result_text")
        if isinstance(s, str) and s.strip():
            short_text = s.strip()
        if isinstance(f, str) and f.strip():
            full_text = f.strip()

    if full_text is None:
        full_text = raw
    if short_text is None:
        short_text = _to_short_text(full_text)
    return short_text, full_text


def _to_short_text(text: str, *, max_len: int = 60) -> str:
    cleaned = text.strip()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[:max_len].rstrip() + "..."


async def run_image_describe_job(*, job_id: str, llm_service) -> None:
    job = image_describe_job_store.get(job_id)
    if job is None:
        return

    image_describe_job_store.update(
        job_id,
        status="running",
        started_at=now_iso_kst(),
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
        raw = result if isinstance(result, str) else ""
        raw = html.unescape(raw).strip()
        if not raw:
            raise RuntimeError("empty_response")

        short_text, full_text = _parse_describe_result(raw)

        image_describe_job_store.update(
            job_id,
            status="succeeded",
            short_result_text=short_text,
            full_result_text=full_text,
            result_text=short_text,
            responded_at=now_iso_kst(),
        )
    except Exception as e:
        logger.exception("Image describe job failed job_id=%s", job_id)
        image_describe_job_store.update(
            job_id,
            status="failed",
            error=str(e),
            responded_at=now_iso_kst(),
        )


def schedule_image_describe_job(*, job_id: str, llm_service) -> None:
    asyncio.create_task(
        run_image_describe_job(job_id=job_id, llm_service=llm_service)
    )
