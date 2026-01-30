import os


def tts_debug_enabled() -> bool:
    """GPT-SoVITS 디버그 로깅 활성화 여부 확인

    환경변수 `GPT_SOVITS_DEBUG` 값이 아래 중 하나일 때 True를 반환한다.
    - 1
    - true
    - True

    Returns:
        bool: 디버그 로깅 활성화 여부
    """

    return os.environ.get("GPT_SOVITS_DEBUG", "0") in {"1", "true", "True"}


def tts_debug_preview(s: str, max_len: int = 160) -> str:
    """디버그 출력용 문자열 프리뷰 생성

    개행을 공백으로 치환하고, `max_len`을 초과하면 잘라서 `...`을 덧붙인다.

    Args:
        s (str): 원본 문자열
        max_len (int, optional): 최대 길이. Defaults to 160.

    Returns:
        str: 디버그 출력용 프리뷰 문자열
    """

    s = s.replace("\n", " ")
    if len(s) <= max_len:
        return s
    return s[:max_len] + "..."
