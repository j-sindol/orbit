import asyncio
import html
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
        "반드시 한 개의 텍스트만 출력한다. 추가 의견/조언/해설 금지.\n"
        "아이가 무엇을 하고 있는지, 주변 상황, 표정/행동에서 합리적으로 추론 가능한 감정 상태를 포함한다.\n"
        "추측/과장/인과 단정 금지. 사진만으로 판단 불가하면 '불명'으로 둔다.\n\n"
        "다음 조건 중 하나라도 해당하면 반드시 '해석 불능'만 출력한다:\n"
        "- 사람이 없다\n"
        "- 너무 어둡거나 흐려서 인식 자체가 불가능하다\n"
        "- 아이의 사진이 아니다\n\n"
        "위험한 상황(넘어짐/울음/피/위험한 물건/위험한 자세/화재 등)이 감지되면, 출력 텍스트의 맨 앞에 '[위험] '을 붙인다.\n"
    )

    try:
        result = await llm_service.generate_response_with_image_uri(
            prompt=prompt,
            image_uri=job.s3_url,
        )
        text = result if isinstance(result, str) else ""
        text = html.unescape(text).strip()
        if not text:
            raise RuntimeError("empty_response")

        image_describe_job_store.update(
            job_id,
            status="succeeded",
            result_text=text,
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
