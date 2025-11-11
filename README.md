# PhoneBoard - Multi-Device Android Automation System

16대의 Samsung Galaxy S8 디바이스를 사용한 YouTube 자동화 시스템

## 📁 프로젝트 구조

```
phoneboard/
├── src/                          # 소스 코드
│   ├── core/                     # 핵심 파이프라인
│   │   ├── orchestrator.py       # 메인 오케스트레이터
│   │   ├── dispatcher.py         # 작업 분배
│   │   ├── device_agent.py       # 디바이스 에이전트
│   │   └── executors.py          # YouTube 실행기
│   │
│   ├── recovery/                 # 복구 시스템
│   │   ├── smart_recovery_system.py      # 지능형 5단계 복구
│   │   ├── google_ban_recovery.py        # 구글 플래그 복구
│   │   ├── quick_reset_youtube.py        # YouTube 빠른 초기화
│   │   └── factory_reset_automation.py   # 공장 초기화
│   │
│   ├── device/                   # 디바이스 관리
│   ├── nekobox/                  # NekoBox VPN 관리
│   ├── youtube/                  # YouTube 자동화
│   ├── network/                  # 네트워크 설정
│   ├── laixi/                    # Laixi API 통합
│   ├── setup/                    # 초기 설정
│   ├── models/                   # 데이터 모델
│   ├── utils/                    # 유틸리티
│   └── adapters/                 # 어댑터 (로거)
│
├── gui/                          # GUI 인터페이스
│   ├── main_window.py            # 메인 윈도우
│   ├── device_panel.py           # 디바이스 패널
│   ├── recovery_panel.py         # 복구 패널
│   ├── settings_panel.py         # 설정 패널
│   └── logs_panel.py             # 로그 패널
│
├── tests/                        # 테스트 파일
│   ├── core/                     # 코어 테스트
│   ├── youtube/                  # YouTube 테스트
│   ├── nekobox/                  # NekoBox 테스트
│   ├── network/                  # 네트워크 테스트
│   ├── setup/                    # 설정 테스트
│   └── laixi/                    # Laixi 테스트
│
├── scripts/                      # 유틸리티 스크립트
│   ├── deployment/               # 배포 스크립트
│   └── utils/                    # 유틸리티 스크립트
│
├── docs/                         # 문서
│   ├── guides/                   # 사용 가이드
│   ├── reports/                  # 구현 리포트
│   ├── analysis/                 # 분석 문서
│   └── archive/                  # 아카이브
│
├── config/                       # 설정 파일
├── laixi_scripts/               # Laixi JavaScript 스크립트
├── 00_mapping/                  # 매핑 데이터
├── 01_input/                    # 입력 데이터
├── 03_output/                   # 출력 데이터
├── screenshots/                 # 디버그 스크린샷
│
├── main.py                      # CLI 진입점
├── run_gui.py                   # GUI 진입점
└── requirements.txt             # 의존성
```

## 🚀 빠른 시작

### 설치

```bash
# 의존성 설치
pip install -r requirements.txt

# ADB 경로 확인
adb devices
```

### 실행

```bash
# GUI 실행 (권장)
python run_gui.py

# CLI 실행
python main.py

# 디바이스 상태 확인
python -m src.device.check_phoneboard_status
```

## 🖥️ GUI 인터페이스

### 주요 기능
- **디바이스 패널**: 16대 디바이스 실시간 모니터링
- **복구 패널**: 원클릭 복구 시스템
- **설정 패널**: 프록시, WiFi, YouTube 설정
- **로그 패널**: 실시간 로그 모니터링

### GUI 단축키
- `Ctrl+R`: 디바이스 새로고침
- `Ctrl+S`: 설정 저장
- `Ctrl+Q`: 종료

## 🛡️ 복구 시스템

### 지능형 5단계 복구

```bash
# 단일 디바이스
python -m src.recovery.smart_recovery_system DEVICE_ID

# 전체 디바이스
python -m src.recovery.google_ban_recovery --all
```

**복구 단계**:
1. **Level 1**: 설정 파일 방식 (가장 빠름, 5초)
2. **Level 2**: UI Automator 방식 (안정적, 15초)
3. **Level 3**: 고정 좌표 방식 (폴백, 20초)
4. **Level 4**: 반자동 (수동 NekoBox + 자동 YouTube)
5. **Level 5**: 완전 실패 → 긴급 알림

### 구글 플래그 자동 복구

```bash
python -m src.recovery.google_ban_recovery --device DEVICE_ID
```

**워크플로우**:
1. 현재 IP 확인
2. NekoBox 프로필 변경 (새 IP)
3. YouTube 앱 데이터 삭제
4. YouTube 재실행 → 완료 (20초)

## 📱 디바이스 관리

### 초기 설정

```bash
# 단일 디바이스 설정
python -m src.setup.single_device_setup

# 배치 설정 (16대)
python -m src.setup.batch_device_setup
```

### 상태 확인

```bash
python -m src.device.check_phoneboard_status
```

## 🔧 NekoBox VPN 관리

```bash
# 전체 디바이스 설치
python -m src.nekobox.install_nekobox_all_devices

# 프로필 관리
python -m src.nekobox.nekobox_profile_manager

# 프로필 배포
python scripts/deployment/deploy_all_devices.py
```

## 📺 YouTube 자동화

```bash
# YouTube 설치 (전체 디바이스)
python -m src.youtube.install_youtube_all_devices

# 로그인 자동화
python -m src.youtube.google_login_hybrid

# 세션 관리
python -m src.youtube.session_manager
```

## 🧪 테스트

```bash
# 코어 테스트
python -m tests.core.test_phoneboard

# YouTube 테스트
python -m tests.youtube.test_youtube_login_simple

# NekoBox 테스트
python -m tests.nekobox.nekobox_integration_test

# 전체 파이프라인 테스트
python -m tests.core.test_phase4_integration
```

## 📊 주요 기능

### 1. 핵심 파이프라인
- Excel/CSV 데이터 전처리
- 작업 배칭 및 분배
- 16대 디바이스 병렬 실행
- 실행 결과 리포팅

### 2. 복구 시스템
- **지능형 다층 복구**: 5단계 Fallback 전략
- **구글 플래그 자동 복구**: IP 변경 + YouTube 초기화
- **빠른 YouTube 초기화**: 10초 내 복구
- **알림 시스템**: 경고음 + 화면 가이드

### 3. 디바이스 자동화
- ADB 기반 UI Automator
- 동적 UI 요소 감지
- 멀티 셀렉터 폴백 체인
- 스크린샷 디버깅

### 4. 네트워크 관리
- WiFi 자동 연결
- NekoBox VPN 통합
- 프록시 순환 관리
- 네트워크 상태 모니터링

### 5. Laixi API 통합
- 디바이스 원격 제어
- 스크린 미러링
- 터치 이벤트 주입
- Google 로그인 자동화

## 🎯 사용 시나리오

### 시나리오 1: 신규 디바이스 설정

```bash
# 1. 디바이스 연결 확인
adb devices

# 2. 초기 설정
python -m src.setup.single_device_setup

# 3. NekoBox 설치 및 프로필 배포
python -m src.nekobox.install_nekobox_all_devices

# 4. YouTube 설치
python -m src.youtube.install_youtube_all_devices
```

### 시나리오 2: 구글 인증 요청 발생

```bash
# GUI에서 "Quick Recovery" 버튼 클릭
# 또는 CLI:
python -m src.recovery.google_ban_recovery --device DEVICE_ID
```

### 시나리오 3: 16대 일괄 작업

```bash
# GUI에서 "Execute All" 버튼
# 또는 CLI:
python main.py --input 01_input/tasks.csv
```

## 📝 개발 가이드

### 새 모듈 추가

```python
# src/my_module/my_feature.py
from src.adapters.app_logger import AppLogger
from src.device.phoneboard_manager import PhoneBoardManager

class MyFeature:
    def __init__(self):
        self.logger = AppLogger()
        self.manager = PhoneBoardManager()
```

### Import 규칙

```python
# ✅ 올바른 방법
from src.core.orchestrator import Orchestrator
from src.recovery.google_ban_recovery import GoogleBanRecovery

# ❌ 잘못된 방법
from orchestrator import Orchestrator
```

## 📚 문서

- [CLAUDE.md](CLAUDE.md) - Claude Code 가이드
- [AGENTS.md](AGENTS.md) - AI 에이전트 가이드
- [CONTRIBUTING.md](CONTRIBUTING.md) - 기여 가이드
- [docs/guides/](docs/guides/) - 사용 가이드 모음
- [docs/reports/](docs/reports/) - 구현 리포트

## ⚠️ 중요 사항

### 보안
- 민감한 설정은 `.env` 파일로 관리
- Google 계정 정보는 `config/google_accounts.json`에 저장 (gitignore 포함)
- WiFi 자격 증명은 환경 변수 사용 권장

### 성능
- 16대 디바이스 동시 실행 시 USB 허브 대역폭 고려
- 네트워크 안정성 모니터링 필요
- 메모리 사용량 주기적 확인

### 알려진 제한사항
- YouTube 앱 UI 변경 시 UI Automator 업데이트 필요
- NekoBox 프로필 자동 생성은 불안정할 수 있음
- 공장 초기화는 수동 확인 필요

## 📞 지원

문제 발생 시:
1. `screenshots/` 디렉토리에서 스크린샷 확인
2. `logs/` 디렉토리에서 로그 확인
3. GUI의 로그 패널에서 실시간 로그 확인
4. 테스트 스크립트 실행하여 디버깅

## 🎉 버전 히스토리

### v2.1 (2025-11-11)
- ✅ 코드베이스 완전 정리
- ✅ 파일 구조 최적화
- ✅ README 업데이트
- ✅ .gitignore 개선

### v2.0 (2025-10-29)
- ✅ 코드베이스 완전 재구성
- ✅ 지능형 5단계 복구 시스템
- ✅ GUI 인터페이스 추가
- ✅ 70+ 파일 체계적으로 정리

## 📄 라이선스

Private Project

---

**개발**: xAsh-Ai
**프로젝트**: PhoneBoard Multi-Device Automation
**마지막 업데이트**: 2025-11-11
