# PhoneBoard 코드베이스 재구성 플랜

## 현재 문제점
- 70+ 파일이 루트 디렉토리에 평면 구조로 존재
- 테스트 파일, 핵심 모듈, 유틸리티가 섞여 있음
- 관련 기능끼리 그룹화되지 않음
- GUI 추가 시 더욱 복잡해질 것

## 새로운 폴더 구조

```
phoneboard/
├── src/                          # 핵심 소스 코드
│   ├── core/                     # 핵심 파이프라인
│   │   ├── __init__.py
│   │   ├── orchestrator.py       # 메인 오케스트레이터
│   │   ├── dispatcher.py         # 작업 분배
│   │   ├── device_agent.py       # 디바이스 에이전트
│   │   ├── executors.py          # YouTube 실행기
│   │   ├── advanced_executors.py
│   │   ├── preprocess.py         # 전처리
│   │   ├── mapping_join.py       # 데이터 조인
│   │   ├── batching.py           # 배칭
│   │   └── reporting_ops.py      # 리포팅
│   │
│   ├── device/                   # 디바이스 관리
│   │   ├── __init__.py
│   │   ├── phoneboard_manager.py # PhoneBoard 매니저
│   │   ├── check_phoneboard_status.py
│   │   └── ports.py
│   │
│   ├── recovery/                 # 복구 시스템 (NEW!)
│   │   ├── __init__.py
│   │   ├── smart_recovery_system.py     # 지능형 복구
│   │   ├── google_ban_recovery.py       # 구글 플래그 복구
│   │   ├── quick_reset_youtube.py       # YouTube 빠른 초기화
│   │   ├── factory_reset_automation.py  # 공장 초기화
│   │   └── notification_system.py       # 알림 시스템
│   │
│   ├── nekobox/                  # NekoBox 관련
│   │   ├── __init__.py
│   │   ├── nekobox_profile_manager.py
│   │   ├── nekobox_vpn_controller.py
│   │   ├── nekobox_launcher.py
│   │   ├── nekobox_downloader.py
│   │   ├── simple_nekobox_profile_creator.py
│   │   └── install_nekobox_all_devices.py
│   │
│   ├── youtube/                  # YouTube 관련
│   │   ├── __init__.py
│   │   ├── youtube_apk_manager.py
│   │   ├── youtube_apk_auto_installer.py
│   │   ├── youtube_apk_version_downloader.py
│   │   ├── enhanced_apk_downloader.py
│   │   ├── install_youtube_simple.py
│   │   ├── install_youtube_all_devices.py
│   │   ├── youtube_task_creator.py
│   │   ├── youtube_automation_comparison.py
│   │   └── download_youtube_apk_manual.py
│   │
│   ├── network/                  # 네트워크 관리
│   │   ├── __init__.py
│   │   ├── wifi_auto_connector.py
│   │   ├── wifi_auto_connector_improved.py
│   │   ├── network_connection_manager.py
│   │   ├── ethernet_sharing_manager.py
│   │   ├── static_ip_configurator.py
│   │   ├── network_solutions.py
│   │   ├── no_wifi_network_solution.py
│   │   └── connect_devices_to_wifi.py
│   │
│   ├── laixi/                    # Laixi 통합
│   │   ├── __init__.py
│   │   ├── laixi_automation_bridge.py
│   │   ├── laixi_phoneboard_solution.py
│   │   └── install_laixi_app.py
│   │
│   ├── setup/                    # 초기 설정
│   │   ├── __init__.py
│   │   ├── single_device_setup.py
│   │   └── batch_device_setup.py
│   │
│   ├── models/                   # 데이터 모델
│   │   ├── __init__.py
│   │   ├── domain_models.py
│   │   └── policies.py
│   │
│   ├── adapters/                 # 어댑터 (기존 유지)
│   │   ├── __init__.py
│   │   └── app_logger.py
│   │
│   └── utils/                    # 유틸리티
│       ├── __init__.py
│       ├── simple_proxy.py
│       ├── remove_emojis.py
│       └── fix_video_availability.py
│
├── tests/                        # 모든 테스트 파일
│   ├── __init__.py
│   ├── core/
│   │   ├── test_phoneboard.py
│   │   ├── test_phase2.py
│   │   └── test_single_device.py
│   │
│   ├── youtube/
│   │   ├── test_auto_youtube_install.py
│   │   ├── test_complete_auto_youtube.py
│   │   ├── test_youtube_apk_flow.py
│   │   ├── test_youtube_automation.py
│   │   └── test_real_devices_ui_detection.py
│   │
│   ├── nekobox/
│   │   ├── nekobox_integration_test.py
│   │   ├── test_nekobox_quick.py
│   │   ├── test_nekobox_proxy_improved.py
│   │   ├── test_nekobox_profile_creation.py
│   │   ├── test_all_proxies.py
│   │   └── test_proxy_properly.py
│   │
│   ├── network/
│   │   ├── test_wifi_connection_fixed.py
│   │   └── diagnose_wifi_issue.py
│   │
│   ├── setup/
│   │   ├── test_single_device_setup.py
│   │   ├── test_batch_device_setup.py
│   │   └── test_device_initialization.py
│   │
│   └── laixi/
│       └── direct_script_test.py
│
├── gui/                          # GUI 코드 (NEW!)
│   ├── __init__.py
│   ├── main_window.py
│   ├── device_panel.py
│   ├── recovery_panel.py
│   └── settings_panel.py
│
├── config/                       # 설정 파일 (기존)
│   ├── required_columns.yml
│   ├── bypass_config.json
│   ├── fallback_config.json
│   ├── single_device_config.json
│   └── batch_device_config.json
│
├── laixi_scripts/               # Laixi JS 스크립트 (기존)
│   ├── master_automation.js
│   ├── youtube_comment_automation.js
│   └── network_automation.js
│
├── 00_mapping/                  # 매핑 데이터 (기존)
├── 01_input/                    # 입력 데이터 (기존)
├── 03_output/                   # 출력 데이터 (기존)
├── screenshots/                 # 스크린샷 (기존)
│
├── main.py                      # 메인 진입점 (CLI)
├── main_gui.py                  # GUI 진입점 (NEW!)
├── requirements.txt
├── README.md
└── CLAUDE.md
```

## 주요 변경사항

### 1. 모듈화 (Modularization)
- **src/core/**: 핵심 파이프라인 (orchestrator, dispatcher, executors)
- **src/recovery/**: 복구 시스템 (새로 추가된 기능들)
- **src/device/**: 디바이스 관리
- **src/nekobox/**: NekoBox 관련 모든 기능
- **src/youtube/**: YouTube 관련 모든 기능
- **src/network/**: 네트워크 관련 기능
- **src/setup/**: 초기 설정 및 배치 설정

### 2. 테스트 분리
- 모든 `test_*.py` 파일을 `tests/` 디렉토리로 이동
- 카테고리별로 서브 디렉토리 구성

### 3. GUI 준비
- `gui/` 디렉토리 생성 (새 기능)
- GUI 컴포넌트 분리

### 4. Import 경로 변경
```python
# Before
from phoneboard_manager import PhoneBoardManager

# After
from src.device.phoneboard_manager import PhoneBoardManager
```

## 마이그레이션 단계

1. ✅ 새 폴더 구조 생성
2. ✅ 파일 분류 및 이동
3. ✅ Import 경로 수정
4. ✅ 테스트 실행 확인
5. ✅ README 업데이트
6. ✅ CLAUDE.md 업데이트

## 예상 효과

- ✅ 파일 찾기 쉬움
- ✅ 관련 기능끼리 그룹화
- ✅ GUI 추가 시 깔끔한 구조
- ✅ 새 개발자 온보딩 쉬움
- ✅ 유지보수성 향상
