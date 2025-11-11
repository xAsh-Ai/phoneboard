<<<<<<< HEAD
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
│   │   ├── executors.py          # YouTube 실행기
│   │   └── ...
│   │
│   ├── recovery/                 # 🆕 복구 시스템
│   │   ├── smart_recovery_system.py      # 지능형 5단계 복구
│   │   ├── google_ban_recovery.py        # 구글 플래그 복구
│   │   ├── quick_reset_youtube.py        # YouTube 빠른 초기화
│   │   ├── factory_reset_automation.py   # 공장 초기화
│   │   └── notification_system.py        # 알림 시스템
│   │
│   ├── device/                   # 디바이스 관리
│   ├── nekobox/                  # NekoBox VPN 관리
│   ├── youtube/                  # YouTube APK 관리
│   ├── network/                  # 네트워크 설정
│   ├── laixi/                    # Laixi 통합
│   ├── setup/                    # 초기 설정
│   ├── models/                   # 데이터 모델
│   ├── utils/                    # 유틸리티
│   └── adapters/                 # 어댑터 (로거)
│
├── tests/                        # 테스트 파일
│   ├── core/
│   ├── youtube/
│   ├── nekobox/
│   ├── network/
│   ├── setup/
│   └── laixi/
│
├── gui/                          # 🆕 GUI (준비 중)
│
├── config/                       # 설정 파일
├── laixi_scripts/               # Laixi JavaScript 스크립트
├── 00_mapping/                  # 매핑 데이터
├── 01_input/                    # 입력 데이터
├── 03_output/                   # 출력 데이터
├── screenshots/                 # 디버그 스크린샷
│
├── main.py                      # CLI 진입점
└── reorganize_codebase.py       # 코드베이스 재구성 스크립트
```

## 🚀 빠른 시작

### 설치

```bash
pip install -r requirements.txt
```

### 기본 실행

```bash
# 전체 파이프라인 실행
python main.py

# 디바이스 상태 확인
python -m src.device.check_phoneboard_status
```

## 🛡️ 복구 시스템 (Recovery System)

### 구글 플래그 자동 복구

```bash
# 단일 디바이스 복구
python -m src.recovery.google_ban_recovery --device DEVICE_ID

# 전체 디바이스 복구
python -m src.recovery.google_ban_recovery --all
```

### 지능형 5단계 복구 시스템

```bash
python -m src.recovery.smart_recovery_system DEVICE_ID
```

**복구 단계**:
1. Level 1: 설정 파일 방식 (가장 빠름)
2. Level 2: UI Automator 방식
3. Level 3: 고정 좌표 방식
4. Level 4: 반자동 (수동 NekoBox + 자동 YouTube)
5. Level 5: 완전 실패 → 긴급 알림

### YouTube 빠른 초기화

```bash
python -m src.recovery.quick_reset_youtube DEVICE_ID
```

## 📱 디바이스 관리

### 상태 확인

```bash
python -m src.device.check_phoneboard_status
```

### 디바이스 초기 설정

```bash
# 단일 디바이스
python -m src.setup.single_device_setup

# 배치 설정
python -m src.setup.batch_device_setup
```

## 🔧 NekoBox VPN 관리

```bash
# NekoBox 설치 (전체 디바이스)
python -m src.nekobox.install_nekobox_all_devices

# 프로필 관리
python -m src.nekobox.nekobox_profile_manager
```

## 📺 YouTube APK 관리

```bash
# YouTube 설치 (전체 디바이스)
python -m src.youtube.install_youtube_all_devices

# APK 자동 다운로드 & 설치
python -m src.youtube.youtube_apk_auto_installer
```

## 🧪 테스트

```bash
# 코어 테스트
python -m tests.core.test_phoneboard

# YouTube 테스트
python -m tests.youtube.test_complete_auto_youtube

# NekoBox 테스트
python -m tests.nekobox.nekobox_integration_test

# 복구 시스템 테스트
python -m tests.setup.test_device_initialization
```

## 📊 주요 기능

### 1. 핵심 파이프라인
- Excel/CSV 데이터 전처리
- 작업 배칭 및 분배
- 16대 디바이스 병렬 실행
- 실행 결과 리포팅

### 2. 복구 시스템 🆕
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

## 🎯 사용 시나리오

### 시나리오 1: 구글 인증 요청 발생

```bash
# 자동 복구 실행
python -m src.recovery.google_ban_recovery --device DEVICE_ID

# 워크플로우:
# 1. 현재 IP 확인
# 2. NekoBox 프로필 변경 (새 IP)
# 3. YouTube 앱 데이터 삭제 (pm clear)
# 4. YouTube 재실행
# → 총 20초
```

### 시나리오 2: 16대 동시 복구

```bash
python -m src.recovery.google_ban_recovery --all

# → 전체 디바이스 순차 복구
```

### 시나리오 3: 최악의 시나리오 (모든 자동화 실패)

```
Level 4 실행:
→ 화면에 수동 가이드 표시
→ "NekoBox에서 다음 프로필 선택하세요"
→ 사용자가 선택 → Enter
→ YouTube 자동 초기화
→ 완료!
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
```

### Import 규칙

```python
# ✅ 올바른 방법
from src.core.orchestrator import Orchestrator
from src.recovery.google_ban_recovery import GoogleBanRecovery

# ❌ 잘못된 방법 (구버전)
from orchestrator import Orchestrator
from google_ban_recovery import GoogleBanRecovery
```

## 🔄 마이그레이션 (구버전 → 신버전)

기존 스크립트를 사용 중이라면:

```bash
# Import 경로 자동 변환 도구 (준비 중)
python scripts/migrate_imports.py
```

## 📚 문서

- [CLAUDE.md](CLAUDE.md) - Claude Code 가이드
- [REORGANIZATION_PLAN.md](REORGANIZATION_PLAN.md) - 재구성 플랜
- [flowchart.txt](flowchart.txt) - 시스템 플로우차트

## 🤝 기여

1. 새 기능은 적절한 `src/` 서브디렉토리에 추가
2. 테스트는 `tests/` 디렉토리에 추가
3. Import는 `from src.module.file import Class` 형식 사용

## ⚠️ 중요 사항

### 보안
- WiFi 자격 증명은 환경 변수로 관리 권장
- ADB 경로는 자동 감지됨

### 확장성
- 현재 16대 디바이스 지원
- USB 허브 대역폭 제한 고려
- In-memory 작업 큐 (Redis 마이그레이션 권장)

### 알려진 제한사항
- YouTube 앱 UI 변경 시 UI Automator 업데이트 필요
- NekoBox 프로필 자동 생성은 불안정할 수 있음
- 공장 초기화는 수동 확인 필요

## 📞 지원

문제 발생 시:
1. `screenshots/` 디렉토리 확인
2. `alerts.log` 파일 확인
3. 테스트 스크립트 실행하여 디버깅

## 🎉 최신 업데이트

### v2.0 (2025-10-29)
- ✅ 코드베이스 완전 재구성
- ✅ 모듈화 및 폴더 구조 개선
- ✅ 지능형 5단계 복구 시스템 추가
- ✅ 알림 시스템 추가
- ✅ GUI 준비 완료
- ✅ 70+ 파일 체계적으로 정리

## 📄 라이선스

Private Project
=======
# phoneboard
>>>>>>> fe8e402871556efee56f73304021e525ec12dbef
