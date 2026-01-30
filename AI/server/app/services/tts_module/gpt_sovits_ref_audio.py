import os
from typing import Tuple


def tts_ref_limits() -> Tuple[float, float]:
    """reference wav 길이 제한(min/max) 로드

    환경변수 기반으로 reference audio 길이 제한 값을 읽고, 안전하게 보정한다.

    - GPT_SOVITS_REF_MIN_SEC (default: 3.0)
    - GPT_SOVITS_REF_MAX_SEC (default: 10.0)

    Returns:
        Tuple[float, float]: (min_sec, max_sec)
    """

    try:
        min_sec = float(os.environ.get("GPT_SOVITS_REF_MIN_SEC", "3.0"))
    except (TypeError, ValueError):
        min_sec = 3.0
    try:
        max_sec = float(os.environ.get("GPT_SOVITS_REF_MAX_SEC", "10.0"))
    except (TypeError, ValueError):
        max_sec = 10.0

    if min_sec < 0:
        min_sec = 0.0
    if max_sec <= 0:
        max_sec = 10.0
    if max_sec < min_sec:
        max_sec = min_sec

    return min_sec, max_sec
