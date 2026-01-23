# 🚼 Smart Stroller – 육아 이동 스트레스를 줄이는 스마트 유모차 서비스

## 서비스 한 줄 소개
**육아 이동 스트레스를 줄이는 스마트 유모차 통합 안전·안심 서비스**

## 팀 소개

| 역할 | 담당자 |
|----|----|
| HW | 김병우(팀장), 장유진 |
| AI | 권대일 |
| FE | 안수연, 문현아 |
| BE | 윤정아, 문현아 |
| Infra | 윤정아 |

---

## 📜 팀 규칙 & 컨벤션

> 팀 협업을 위한 규칙과 컨벤션은 아래 문서를 따릅니다.

- 📄 [Git 브랜치 & 커밋 메시지 규칙](./docs/convention/GIT_CONVENTION.md)
- 📄 [EMB 코드 컨벤션](./docs/convention/EMB_CONVENTION.md)
- 📄 [BE / AI Python 코드 컨벤션](./docs/convention/BE_AI_PYTHON_CONVENTION.md)
- 📄 [Frontend 코드 컨벤션](./docs/convention/FE_CONVENTION.md)

## ⚙️ 개발 산출물

- 📄 [기능 목록](./docs/deliverables/기능목록_A304.pdf)
- 📄 [ERD](./docs/deliverables/ERD_A304.png)
- 📄 [와이어 프레임](./docs/deliverables/와이어%20프레임_A304.zip)
- 📄 [화면정의서](./docs/deliverables/화면정의서_A304.pdf)
- 📄 [시퀀스 다이어그램](./docs/deliverables/시퀀스%20다이어그램_A304.zip)


---

## 서비스 개요

육아 외출은 짐, 안전, 아이의 컨디션까지 동시에 신경 써야 하는 고부담 활동입니다.  
본 프로젝트는 **유모차 주행 안전 + 유아 상태 인식 + 보호자 안심 기능**을 하나로 통합한  
**AIoT 기반 스마트 유모차 서비스**를 목표로 합니다.

---

## 주요 기능

### 주행 안전 & 보조
1. **오르막 보조 주행 (Assist Driving)**  
   - 경사 감지 시 저속 파워 보조로 보호자 힘 부담 감소

2. **내리막 손놓음 안전 제동**  
   - 손잡이 이탈 감지 시 모터 OFF + 브레이크 자동 체결  
   - 내리막 미끄럼 사고 예방

---

### 유아 상태 인식 & 대응
3. **유아 얼굴 상태 감지**  
   - 표정 및 자세 기반으로 불안 / 울음 / 주의 분산 징후 감지  
   - 상태 변화 시 이벤트 생성

4. **맞춤 콘텐츠 자동 제공**  
   - 상태에 맞는 노래 / 영상 / 화이트 노이즈 자동 재생  
   - 보호자 앱에서 수동 제어 가능

5. **보호자 음성 기반 TTS 안내**  
   - “괜찮아~ 엄마가 여기 있어” 등 안정 멘트 제공  
   - 보호자 음성 또는 선택 음색 기반 TTS 지원

---

### 모니터링 & 기록
6. **대시보드 / 알림 / 로그 제공**
   - 주행 정보, 유아 상태 이벤트 실시간 확인
   - 이동 및 상태 로그 기반 리포트 제공

---

## 프로젝트 특장점 (기능 관점)

1. **오르막 파워 어시스트 + 내리막 안전 제동**을 동시에 고려한 유모차 주행 설계
2. **유아 상태 인식 기반 맞춤 콘텐츠 제공**으로 보호자 개입 최소화

---

## 프로젝트 차별점 (기술 관점)

1. **유아 표정 + 포즈 Late Fusion**
   - 단일 모델 대비 오탐 감소
   - 상태 점수 기반 이벤트 및 콘텐츠 트리거링

2. **상태 이벤트 반응형 TTS 시스템**
   - 보호자 음성을 활용한 정서 안정 메시지 제공

3. **Jetson – Raspberry Pi 분리 아키텍처**
   - Jetson: 비전 처리, 모터 제어
   - RPi: 센서, 통신 담당  
   → 지연 발생 시에도 **독립 안전 제동 경로 유지**

---

## AI 활용 
1. **유아 얼굴 탐지 및 감정 분류**
   - YOLOv8 기반 얼굴 탐지
   - 감정 분류 모델 적용

2. **TTS & Voice Cloning**
   - 보호자 음성 기반 안정 멘트 생성
   - 상황 반응형 음성 출력

---

## 기술 스택

### Frontend / Mobile
- **Framework**: React Native  
- **Tech**: JavaScript, Zustand, Tailwind CSS

### AI
- Python 3.10  
- PyTorch, ONNX, TFLite  
- OpenCV, NumPy, Librosa

### Backend
- Python 3.10
- FastAPI  

### Database
- PostgreSQL  

### Hardware
- Python 3.10, C++  
- Linux  
- NVIDIA Jetson, Raspberry Pi

### Infrastructure
- AWS EC2  
- Docker

---

## 현재 단계
- 프로젝트 개요 및 아키텍처 정의 단계
- MVP 기능 설계 및 역할 분담 완료
