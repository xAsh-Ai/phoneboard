# 의존성 그래프 (High-Level)

본 그래프는 주요 실행 경로의 의존성을 상위 수준에서 요약한 것이다. 세부 import 관계는 `all_imports.txt`에서 확인 가능하다.

```
phoneboard.pyw
  └─ gui/main_window.py
       └─ gui/controllers.py
            ├─ nekobox/proxy_pool_manager.py
            ├─ nekobox/nekobox_vpn_controller.py
            ├─ nekobox/hybrid_nekobox_profile_creator.py
            │    └─ adapters/app_logger.py
            ├─ nekobox/nekobox_profile_manager.py (instantiated, 미사용)
            ├─ laixi/laixi_api_client.py
            ├─ laixi/laixi_device_mapper.py
            ├─ laixi/laixi_websocket_client.py
            ├─ adapters/app_logger.py
            ├─ subprocess (direct ADB commands)
            └─ threading / tkinter (GUI 업데이트)
```

```
main.py
  ├─ adapters/app_logger.py
  ├─ adapters/task_api_client_local.py
  ├─ src/core/preprocess.py
  ├─ src/core/mapping_join.py
  ├─ src/core/batching.py
  ├─ src/core/dispatcher.py
  ├─ src/core/reporting_ops.py
  ├─ src/core/orchestrator.py
  │    ├─ device_agent.py
  │    │    └─ executors.py (ADBYouTubeExecutor)
  │    └─ ports.py / domain_models.py
  └─ phoneboard_manager.py (run_device_agents)
       ├─ youtube_apk_manager.py
       ├─ youtube_apk_auto_installer.py
       │    ├─ wifi_auto_connector.py
       │    └─ youtube_apk_manager.py
       └─ enhanced_apk_downloader.py
```

```
gui/controllers.py (VPN 플로우)
  ├─ ProxyPoolManager → ip.txt (프록시 목록)
  ├─ SimpleNekoBoxProfileCreator (고정 좌표 프로필 생성)
  ├─ NekoBoxVPNController → UIAutomator XML (dump) → adb shell
  └─ threading.Thread 로 디바이스별 비동기 처리
```

```
ADBYouTubeExecutor (src/core/executors.py)
  ├─ subprocess (adb)
  ├─ xml.etree.ElementTree (UI dump 파싱)
  ├─ screensots/ (UI 디버그 저장)
  └─ domain_models.ExecResult / ReasonCode
```

```
NekoBoxProfileManager / Recovery Scripts
  ├─ adapters.app_logger.AppLogger
  ├─ phoneboard_manager.PhoneBoardManager (디바이스 스캔)
  ├─ json/xml (UI Automator)
  └─ 공유 util 패턴: _get_adb_path, _adb_command (중복 다수)
  └─ Legacy 좌표 기반 프로필 생성기는 `nekobox/_deprecated/` 아래로 이동 (문서 참고용)
```

## 잠재 순환 의존성
- 현재 파악된 Python import 순환은 없음. `gui/controllers.py`가 `SimpleNekoBoxProfileCreator`와 `HybridNekoBoxProfileCreator`를 동시에 import하려다 일부 미사용 상태.
- `nekobox_profile_manager.py`와 `recovery/*`, `setup/*` 사이에는 단방향 의존 관계만 존재.

## Dead Code 후보
- `nekobox_launcher.py`, `install_nekobox_all_devices.py`, `youtube_automation_comparison.py` 등은 다른 모듈에서 import되지 않으며 독립 실행 스크립트임. 사용 여부 확인 후 `_deprecated/` 이동 고려.
- `HybridNekoBoxProfileCreator`는 import는 되나 인스턴스화되지 않아 미사용 상태.
