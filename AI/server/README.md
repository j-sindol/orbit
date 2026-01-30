# AI Server Specification (MVP)

## 1. 개요

* **목표:** 2세 ~ 4세 유아를 대상으로 하는 AI 대화형 챗봇 서비스 및 일일 요약 리포트 생성 기능의 AI 코어 서버 구축 및 기능 검증.
* **주요 역할:** 발화 단위 오디오 수신(Base64) → 음성 인식(STT) → 대화 생성(LLM) → 음성 합성(TTS) → 오디오 반환(Base64)의 파이프라인 처리, 하루 단위 log 데이터 + LLM 기록을 통한 하루 요약 리포트 생성
* **특징:** 디스크 I/O를 배제한 **In-Memory 데이터 처리**로 지연 시간(Latency) 최소화.

## 2. 개발 환경 및 공통 설정

* **언어:** Python 3.10 (기준)
* **가상환경:** Conda
* **서버 프레임워크:** FastAPI
* **외부 연결 (MVP):** `ngrok`을 이용한 로컬 포트 터널링 (개발 및 검증 단계 한정)
* **하드웨어:** NVIDIA V100 (32GB VRAM) 1장 활용

## 3. 사용할 라이브러리 (Tech Stack)

* **Web Framework:** `fastapi`, `uvicorn`, `pydantic`
* **STT:** `faster-whisper`
* **LLM:** `google-genai` (Gemini 2.0 Flash Lite 연동)
* **TTS:** `gpt-sovits` (GPT-SoVITS 기반)
* **Audio Processing:** `pyaudio` (또는 `io`, `base64` 표준 라이브러리 활용)

## 4. 기능 상세 명세

### 4.1. 인터페이스 (API)

* **프로토콜:** HTTP POST
* **요청 포맷 (Request):** JSON (메타데이터 + **Base64 Encoded Audio String**)
* **응답 포맷 (Response):** JSON (텍스트 결과 + **Base64 Encoded Audio String**)
* **Base Path:** `/api/v1/ai`
* **Endpoints:**
  * `POST /api/v1/ai/chat/process`
  * `POST /api/v1/ai/reports/daily`
  * `GET /api/v1/ai/health`
  * `GET /api/v1/ai/`

### 4.2. STT (음성 입력)

* **역할:** 수신된 Base64 오디오 데이터를 디코딩하여 텍스트로 변환.
* **타겟:** 2세 ~ 4세 유아 (부정확한 발음 고려).
* **VAD 처리:** 메인 백엔드(또는 클라이언트)에서 발화 종료가 감지된 오디오만 수신.
* **모델:** `seastar105/whisper-small-komixv2`
* **엔진:** `faster-whisper` (GPU 가속 활용)
* **입력/출력:** Bytes Object (In-Memory) → Text String

### 4.3. LLM (대화 엔진)

* **역할:** 사용자의 질문에 대한 적절한 답변 생성 및 페르소나 유지.
* **모델:** `gemini-2.0-flash-lite` (API 호출)
* **입력/출력:** User Text → AI Text
* **프롬프팅 전략:**
* **System Instruction:**
* "너는 아이들의 다정한 친구 '코코'야."
* "어려운 단어는 쓰지 말고, 의성어(칙칙폭폭, 멍멍)와 의태어를 많이 사용해."
* "문장은 짧고 간결하게(10단어 이내) 끊어서 말해."
* "아이의 말에 항상 긍정적으로 공감하고 칭찬해줘."

* **Safety Setting:**
* 유아 정서에 해로운 폭력, 공포, 선정적 콘텐츠 차단 강도 '최상(High)'.
* 개인정보 유출 방지 규칙 적용.

### 4.4. TTS (음성 출력)

* **역할:** 생성된 텍스트를 유아 친화적인 음성으로 변환.
* **모델:** `gpt-sovits` (GPT-SoVITS)
* **출력 처리:** 생성된 오디오를 파일로 저장하지 않고 **BytesIO 스트림**으로 반환.
* **입력/출력:** AI Text → Bytes Object (In-Memory)

## 4.5. LLM (일일 요약 리포트 생성)

* **역할:** 하루 동안의 대화 내용을 요약하고, 부모에게 전달할 리포트 생성.
* **모델:** `gemini-2.0-flash-lite` (API 호출)
* **엔진:** `google-genai`
* **입력/출력:** User Text + log_data → AI Text

### 4.6. 일일 요약 리포트 API (초안)

* **역할:** 하루 동안의 log 데이터를 기반으로 요약 리포트 텍스트를 생성.
* **요청/응답:** JSON
* **Endpoint:** `POST /api/v1/ai/reports/daily`
* **비고:** 현재는 `history/chat_history.json` 기반의 임시 입력으로 LLM을 호출해 `report_text`를 생성합니다.

## 5. 데이터 흐름 (Pipeline)

1. **Request:** 메인 백엔드 서버가 AI 서버에 `POST` 요청 (Body에 Base64 오디오 포함).

2. **Decode:** AI 서버는 수신된 Base64 문자열을 디코딩하여 메모리 상의 `Bytes` 객체로 변환.

3. **Process:**
* `[STT]` `Bytes` 객체를 `faster-whisper`에 입력하여 텍스트 변환.
* `[LLM]` 텍스트를 Gemini API에 전송하여 답변 생성.
* `[TTS]` 답변 텍스트를 GPT-SoVITS로 변환하되, 결과물을 메모리 버퍼(`BytesIO`)에 기록.

4. **Encode:** TTS 결과물(`Bytes`)을 다시 Base64 문자열로 인코딩.

5. **Response:** JSON Body에 텍스트와 Base64 오디오를 담아 메인 백엔드로 반환.

---

## 5.1. 실행 방법 (개발)

* **서버 실행 (예시):**
  * `AI/server/app` 경로에서 실행
  * `uvicorn main:app --reload`

---

## 6. 고도화 계획 (Future Improvements)

### 6.1. [High Priority] 네트워크 연결 안정화

* **현황:** `ngrok` 무료 버전 사용 시 세션 만료 및 URL 변경 이슈.
* **개선안:**
* **Port Forwarding + DDNS:** 고정 도메인 직접 접속.
* **Cloudflare Tunnel:** 안정적인 터널링 서비스 도입.
* **VPN:** 보안 강화 시 내부망 구성.

### 6.2. [Medium Priority] 장기 기억 및 개인화

* **vLLM 도입:** 로컬 LLM 서버 구축 (요약 및 정보 추출용).
* **Vector DB:** ChromaDB 등을 도입하여 아이의 취향, 과거 대화 기억 저장.

### 6.3. [Medium Priority] TTS 속도 최적화

* **Streaming TTS:** GPT-SoVITS 스트리밍/저지연 적용 (현재는 턴 단위 생성).
* **Caching:** 자주 사용하는 문장(인사, 추임새 등) 캐싱 처리.

---

# 폴더 구조 (Directory Structure)

```plaintext
AI/
└── server/
    ├── app/
    │   ├── __init__.py
    │   ├── main.py                   # FastAPI 앱 실행 (lifespan에서 서비스 초기화)
    │   │
    │   ├── api/
    │   │   ├── __init__.py
    │   │   ├── endpoints.py          # /chat/process, /reports/daily 등 API 라우터
    │   │   ├── reports.py            # POST /reports/daily (일일 리포트 초안)
    │   │   ├── system_endpoints.py   # GET /, GET /health
    │   │   └── schemas.py            # 요청/응답 스키마
    │   │
    │   ├── core/
    │   │   ├── __init__.py
    │   │   └── config.py             # 설정 로딩(.env + config.yaml)
    │   │
    │   ├── services/
    │   │   ├── __init__.py
    │   │   ├── bootstrap.py          # 서비스 초기화 오케스트레이션(load/configure)
    │   │   ├── stt_handler.py        # Whisper (BytesIO 입력 처리)
    │   │   ├── llm_handler.py        # Gemini API 핸들러
    │   │   ├── tts_handler.py        # GPT-SoVITS (Bytes 반환)
    │   │   ├── daily_report.py       # history 기반 일일 리포트 생성(임시)
    │   │   └── pipeline.py           # Decode -> STT -> LLM -> TTS -> Encode
    │   │
    │   └── utils/
    │       ├── __init__.py
    │       └── data_utils.py         # Base64 <-> Bytes 변환
    │
    ├── resources/                    # 모델 가중치 및 정적 리소스
    │   ├── models/
    │   └── prompts/
    │
    ├── config.yaml                   # 비밀이 아닌 런타임 설정(device, model path 등)
    ├── .env                          # 시크릿(API Key 등)
    ├── requirements.txt
    └── README.md