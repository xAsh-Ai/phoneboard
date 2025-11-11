# PhoneBoard 코드 인벤토리

이 문서는 PhoneBoard 레포지토리의 주요 파이썬 모듈을 기능 영역별로 분류하고 현재 사용 상태를 기록한다. 상태 분류 기준은 다음과 같다.

- **ACTIVE**: `phoneboard.pyw`, `main.py`, 혹은 GUI/파이프라인 경로에서 직접 또는 간접적으로 사용되고 검증된 코드
- **CANDIDATE**: 실제 사용 여부가 불명확하거나 유사 기능이 공존하여 재검토가 필요한 코드
- **DEPRECATED**: 더 이상 참조되지 않거나 새 구조로 대체 예정인 코드 (삭제 대신 `_deprecated/` 이동 권장)
- **TEST**: 테스트, 실험, 혹은 독립 유틸리티 스크립트

---

## Entry Points & Shell

| 파일 | 역할 | 상태 | 사용처 |
|------|------|------|--------|
| phoneboard.pyw | GUI 런처 (콘솔 숨김) | ACTIVE | 사용자가 GUI 실행 시 직접 더블클릭 |
| main.py | 파이프라인(CLI) 엔트리포인트 | ACTIVE | 운영 파이프라인 실행 스크립트 |
| run_phoneboard.bat | Windows GUI 실행 배치 | ACTIVE | GUI 배포용 |
| CODEX_CODEBASE_CLEANUP_MISSION.md | 현 미션 명세 | ACTIVE | 정리 작업 가이드 |

---

## GUI Layer (`gui/`)

| 파일 | 역할 | 상태 | 사용처 |
|------|------|------|--------|
| gui/main_window.py | Tkinter 메인 윈도우 구성 | ACTIVE | `phoneboard.pyw` |
| gui/controllers.py | GUI ↔ 백엔드 브릿지, VPN/디바이스 제어 | ACTIVE | `gui/main_window.py` |
| gui/device_panel.py | 디바이스 탭 UI | ACTIVE | `gui/main_window.py` |
| gui/recovery_panel.py | 복구 워크플로 UI | ACTIVE | `gui/main_window.py` |
| gui/logs_panel.py | 로그 뷰어 UI | ACTIVE | `gui/main_window.py` |
| gui/settings_panel.py | 환경 설정 UI | ACTIVE | `gui/main_window.py` |
| gui/onboarding.py | 튜토리얼 모달 | ACTIVE | `gui/main_window.py` |
| GUI_README.md | GUI 사용 설명서 | ACTIVE | 개발자 레퍼런스 |
| GUI_UPDATE_REQUIRED.md | 미해결 GUI TODO 목록 | CANDIDATE | 향후 보완 필요 |

---

## Core Pipeline (`src/core/`, 루트 모듈)

| 파일 | 역할 | 상태 | 사용처 |
|------|------|------|--------|
| src/core/orchestrator.py | 전체 워크플로 오케스트레이션 | ACTIVE | `main.py` |
| src/core/preprocess.py | 입력 데이터 전처리 파이프라인 | ACTIVE | `main.py` |
| src/core/mapping_join.py | 캠페인/가격 매핑 조인 | ACTIVE | `main.py` |
| src/core/batching.py | 태스크 배치 분배 | ACTIVE | `main.py` |
| src/core/dispatcher.py | In-memory Task API 서버 | ACTIVE | `main.py`, `device_agent.py` |
| src/core/device_agent.py | 단일 디바이스 실행기 | ACTIVE | `main.py` (`build_device_agent`) |
| src/core/executors.py | ADB 기반 YouTube 자동화 실행 | ACTIVE | `main.py`, tests |
| src/core/reporting_ops.py | 결과 집계/대시보드 | ACTIVE | `main.py` |
| src/core/advanced_executors.py | OpenCV/Tesseract 기반 차세대 실행기 (실험) | CANDIDATE | `tests/core/test_phase2.py` |
| domain_models.py | 공용 데이터 모델 | ACTIVE | 코어 전반 |
| ports.py | 포트/인터페이스 정의 | ACTIVE | 코어 전반 |

---

## Device Management (`src/device/`, 최상위)

| 파일 | 역할 | 상태 | 사용처 |
|------|------|------|--------|
| src/device/phoneboard_manager.py | 디바이스 스캔/초기화/YouTube 설치 | ACTIVE | `main.py`, `setup/single_device_setup.py` |
| src/check_phoneboard_status.py | CLI 상태 점검 스크립트 | CANDIDATE | 독립 실행 |
| src/check_device_resolution.py | 해상도 진단 유틸 | CANDIDATE | 현장 진단용 |
| src/check_installed_apps.py | 앱 설치 여부 점검 | CANDIDATE | 현장 진단용 |

---

## NekoBox VPN (`src/nekobox/`)

| 파일 | 기능 | 상태 | 사용처 |
|------|------|------|--------|
| proxy_pool_manager.py | 프록시 풀 로드/할당 | ACTIVE | `gui/controllers.py` |
| nekobox_vpn_controller.py | UI Automator 기반 VPN 연결/해제 | ACTIVE | `gui/controllers.py`, `setup/single_device_setup.py` |
| hybrid_nekobox_profile_creator.py | UI Automator + 좌표 Hybrid 방식 | ACTIVE | `gui/controllers.py` (기본 전략) |
| _deprecated/simple_nekobox_profile_creator.py | 고정 좌표 Legacy 구현 | CANDIDATE | 문서/테스트 참고용 |
| nekobox_profile_manager.py | UI Automator 기반 프로필 매니저 | CANDIDATE | `setup/single_device_setup.py`, `recovery/google_ban_recovery.py`, tests |
| install_nekobox_all_devices.py | 전 디바이스 NekoBox 설치 스크립트 | CANDIDATE | 현장 자동화용 |
| nekobox_downloader.py | NekoBox APK 다운로드/설치 | CANDIDATE | `setup/single_device_setup.py` |
| nekobox_launcher.py | NekoBox 실행/모니터링 (Legacy) | CANDIDATE | 독립 실행, GUI 미통합 |

> ⚠️ 프로필 생성 로직이 Hybrid(현행) / Legacy Simple / UI Automator Manager 세 갈래로 남아 있어 전략 통합과 공통 데이터 모델 정리가 필요하다.

---

## YouTube Automation (`src/youtube/`)

| 파일 | 기능 | 상태 | 사용처 |
|------|------|------|--------|
| youtube_apk_manager.py | APK 관리/버전 트래킹 | ACTIVE | `phoneboard_manager.py` |
| youtube_apk_auto_installer.py | APK 다운로드 및 설치 자동화 | ACTIVE | `phoneboard_manager.py`, tests |
| enhanced_apk_downloader.py | APKMirror/APKPure 고급 다운로드 | ACTIVE | `phoneboard_manager.py` (ensure) |
| install_youtube_all_devices.py | 전 디바이스 일괄 설치 | CANDIDATE | 운영 스크립트 |
| install_youtube_simple.py | 단순 설치 스크립트 | CANDIDATE | 운영 스크립트 |
| download_youtube_apk_manual.py | 수동 다운로드 도우미 | CANDIDATE | 운영 지원 |
| youtube_apk_version_downloader.py | 버전별 APK 수집 | CANDIDATE | 운영 지원 |
| youtube_automation_comparison.py | 자동화 방식 비교 리포트 | CANDIDATE | 문서성 스크립트 |
| youtube_task_creator.py | 태스크 템플릿 생성기 | CANDIDATE | 독립 실행 |

---

## Laixi Integration (`src/laixi/`, `laixi_scripts/`)

| 파일 | 역할 | 상태 | 사용처 |
|------|------|------|--------|
| src/laixi/laixi_api_client.py | REST API 클라이언트 | ACTIVE | `gui/controllers.py` |
| src/laixi/laixi_websocket_client.py | WebSocket 클라이언트 | ACTIVE | `gui/controllers.py` |
| src/laixi/laixi_device_mapper.py | 디바이스 매핑 | ACTIVE | `gui/controllers.py` |
| laixi_scripts/*.js | Laixi 자동화 스크립트 | CANDIDATE | 하이브리드 모드 준비 |
| laixi_wsapi_demo/** | WebSocket 데모 | CANDIDATE | 개발 참고 |

---

## Network Utilities (`src/network/`)

| 파일 | 역할 | 상태 | 사용처 |
|------|------|------|--------|
| wifi_auto_connector.py | Wi-Fi 자동 연결 (기본) | ACTIVE | `phoneboard_manager.py`, `youtube_apk_auto_installer.py` |
| wifi_auto_connector_improved.py | 개선된 Wi-Fi 커넥터 (실험) | CANDIDATE | 독립 실행 |
| ethernet_sharing_manager.py | 윈도우 인터넷 공유 설정 | CANDIDATE | 운영 지원 |
| network_connection_manager.py | 네트워크 상태 모니터링 | CANDIDATE | 운영 지원 |
| static_ip_configurator.py | 고정 IP 설정 | CANDIDATE | 운영 지원 |
| no_wifi_network_solution.py | Wi-Fi 미검출 시 대응 플로우 | CANDIDATE | 운영 지원 |
| diagnose_wifi_issue.py | Wi-Fi 진단 스크립트 | TEST | 문제 대응 |

---

## Recovery & Setup (`src/recovery/`, `src/setup/`)

| 파일 | 역할 | 상태 | 사용처 |
|------|------|------|--------|
| src/recovery/google_ban_recovery.py | Google 계정 밴 복구 플로우 | CANDIDATE | 현장 재사용 가능 |
| src/recovery/factory_reset_automation.py | 공장 초기화 자동화 | CANDIDATE | 운영 지원 |
| src/recovery/quick_reset_youtube.py | YouTube 캐시 초기화 | CANDIDATE | 운영 지원 |
| src/recovery/smart_recovery_system.py | 다단계 복구 엔진 | CANDIDATE | 향후 통합 후보 |
| src/setup/single_device_setup.py | 단일 디바이스 풀 세팅 | CANDIDATE | 신규 디바이스 온보딩 |
| src/setup/** (기타) | 라우터/앱 정비 스크립트 | CANDIDATE | 필요 시 실행 |

---

## Utilities & Diagnostics

| 파일 | 역할 | 상태 | 사용처 |
|------|------|------|--------|
| src/utils/simple_proxy.py | 간단 프록시 설정 | CANDIDATE | Legacy |
| src/utils/remove_emojis.py | 텍스트 정제 | CANDIDATE | 데이터 클린징 |
| src/utils/fix_video_availability.py | 비디오 접근성 수정 | CANDIDATE | 오퍼레이션 지원 |

---

## Operational Tools (`tools/`)

| 파일 | 역할 | 상태 | 사용처 |
|------|------|------|--------|
| tools/device/check_device_resolution.py | 디바이스 해상도 진단 | CANDIDATE | 현장 수동 진단 |
| tools/device/check_installed_apps.py | ADB 패키지 목록 스캔 | CANDIDATE | 현장 수동 진단 |
| tools/debug/debug_laixi_api.py | Laixi API 엔드포인트 탐색 | CANDIDATE | 통합 디버깅 |
| tools/debug/debug_nekobox_ui.py | NekoBox UI 구조 덤프 | CANDIDATE | UI 좌표 분석 |

---

## Tests (`tests/`, 루트 test_*.py)

| 파일/폴더 | 역할 | 상태 | 주요 대상 |
|-----------|------|------|-----------|
| tests/core/** | 코어 파이프라인/ADB 실행기 테스트 | TEST | `orchestrator`, `ADBYouTubeExecutor` |
| tests/nekobox/** | NekoBox 프로필/연동 테스트 | TEST | `NekoBoxProfileManager`, `NekoBoxVPNController` |
| tests/youtube/** | YouTube 자동화/설치 테스트 | TEST | APK 설치 플로우 |
| test_phoneboard.py 등 루트 test_* | 단일 스크립트형 테스트 | TEST | 기능별 스모크 |

---

## 미분류 스크립트 & 산출물

| 파일 | 설명 | 상태 |
|------|------|------|
| DEVICE_SETUP_README.md | 디바이스 구성 가이드 | ACTIVE |
| NEKOBOX_FULL_AUTOMATION_COMPLETE.md | VPN 자동화 리포트 | ACTIVE |
| NEKOBOX_FIX_APPLIED.md | 최근 수정 기록 | ACTIVE |
| browser_test*.png 등 | 스크린샷 증적 | TEST |

---

## 요약

- GUI와 코어 파이프라인 모듈은 대부분 ACTIVE로 확인되며, `gui/controllers.py`가 NekoBox·Laixi·ADB 실행기와 직접 연결되는 허브 역할을 수행한다.
- NekoBox 영역에는 프로필 생성 로직이 **Hybrid(현행)** / **Legacy Simple** / **UI Automator Manager** 세 버전으로 공존한다. Legacy 구현은 `_deprecated/`로 이동했으나 전략 통합과 공통 데이터 모델 정리가 여전히 필요하다.
- ADB 명령을 직접 다루는 모듈(`phoneboard_manager.py`, `nekobox_*`, `network/*`, `recovery/*` 등)에서 `_get_adb_path`, `_adb_command` 패턴이 반복되므로 공통 유틸리티 추출 대상이다.
- 다양한 설정/복구/네트워크 스크립트는 CANDIDATE로 분류했으며, 실제 운영에서 활용되는지 확인 후 ACTIVE 또는 DEPRECATED로 재정의해야 한다.
