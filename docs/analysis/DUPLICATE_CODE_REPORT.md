# 중복 코드 리포트

## 1. NekoBox 프로필 생성 로직 다중화

| 구현체 | 위치 | 특징 | 비고 |
|--------|------|------|------|
| `SimpleNekoBoxProfileCreator` | `src/nekobox/_deprecated/simple_nekobox_profile_creator.py` | 고정 좌표 9단계 클릭 시퀀스 | Legacy 구현(문서/테스트 참조) |
| `HybridNekoBoxProfileCreator` | `src/nekobox/hybrid_nekobox_profile_creator.py` | UI Automator + 좌표 fallback | GUI 기본 전략 (현행) |
| `NekoBoxProfileManager.configure_proxy_profile` | `src/nekobox/nekobox_profile_manager.py` | 순수 UI Automator 구현 | `setup/`, `recovery/` 스크립트에서 사용 |

**문제점**
- 동일 목적(프로필 생성) 코드가 3곳에 존재하며, 좌표/문자열 상수가 중복된다.
- `Hybrid` 모듈과 `Simple` 모듈이 모두 `SimpleProxyProfile` dataclass를 별도 정의한다.
- GUI는 Hybrid 전략을 기본으로 사용하지만 Legacy Simple/Manager 구현이 공존하여 설정 기반 전략 선택·공통 데이터 모델 정리가 필요하다.

**권장 조치**
1. 공통 인터페이스(`ProfileCreatorProtocol`)를 도입하고 Strategy 패턴으로 두 구현을 선택 가능하게 통합.
2. `SimpleProxyProfile` dataclass를 단일 모듈(예: `nekobox/profile_types.py`)로 이동.
3. GUI에서는 검증된 기본 전략(좌표 기반)을 default로 사용하되, Hybrid/UIAutomator 옵션을 설정에서 선택할 수 있게 확장.

---

## 2. ADB 호출 유틸리티 중복

다수의 모듈에서 동일 패턴의 ADB 래퍼를 각자 구현하고 있다.

- `_get_adb_path` : `phoneboard_manager.py`, `nekobox_*.py`, `network/*.py`, `recovery/*.py`, `setup/*.py`, `tests/*` 등 10개 이상 파일
- `_adb_command` / `_adb_shell` : 위와 동일한 파일군에서 반복
- ADB 명령 문자열 작성 시 `subprocess.run([...])` 과 `subprocess.run("adb ...", shell=True)` 혼용

**문제점**
- 경로 탐색 로직이 수정될 경우 전 파일을 동시에 수정해야 한다.
- 타임아웃/에러 처리 정책이 모듈마다 다르게 적용되어 일관성이 없다.
- 테스트 코드에서도 동일 유틸을 재구현하여 유지 보수 부담 상승.

**권장 조치**
1. `src/utils/adb_helper.py` 신설 (미션 명세에서도 요구)  
   - `get_adb_path()`, `adb_shell(device_id, command, timeout=10)` 등 공용 함수 제공  
   - 옵션: `run_and_log(logger, args, *, check=False)`
2. 모든 모듈에서 로컬 `_get_adb_path`, `_adb_command` 제거 후 공용 유틸 import.
3. 추가적으로 `ADBCommandError` 예외 클래스를 정의해 에러 핸들링 통일.

---

## 3. UI Automator XML 파싱 로직 재사용 부족

| 기능 | 중복 위치 | 설명 |
|------|-----------|------|
| UI dump 추출 (`uiautomator dump` → `/sdcard/window_dump.xml`) | `nekobox_profile_manager.py`, `nekobox_vpn_controller.py`, `hybrid_nekobox_profile_creator.py`, `core/executors.py:UIElementFinder` | 동일 명령/경로/파싱 로직 반복 |
| XML bounds 파싱 → 좌표 | 동일 파일군 | 정규식과 중심좌표 계산 중복 |
| UI 요소 탐색 fallback 패턴 | `Hybrid*`, `ProfileManager`, `Core/UIElementFinder` | selector 체인 로직 중복 |

**권장 조치**
- `utils/ui_automator_helper.py` (또는 `core/ui_helpers.py`) 도입  
  공통 기능: `dump_ui(device_id)`, `parse_bounds(str)`, `find_first(root, selectors)`, `tap_center(adb_helper, bounds)`
- NekoBox, YouTube UI 탐색 모두 해당 헬퍼 사용하도록 통일.

---

## 4. Recovery / Setup 스크립트간 중복

- `recovery/google_ban_recovery.py`, `recovery/factory_reset_automation.py`, `setup/single_device_setup.py` 모두 공통적으로 다음 단계를 구현
  - 디바이스 스캔 (`PhoneBoardManager` 호출 방식 유사)
  - NekoBox 프로필 삭제/재생성
  - YouTube 데이터 초기화 (`pm clear`, `input` 명령)
- 현재는 각 스크립트가 프로필 생성·ADB 명령을 직접 수행한다.

**권장 조치**
- 공통 절차(예: `reset_youtube`, `recreate_proxy_profile`, `activate_vpn`)를 서비스 레이어 모듈로 묶어 스크립트에서 호출만 하도록 단순화.
- `_deprecated/` 폴더 도입 후 오래된 스크립트는 이동/정리.

---

## 5. 데이터 클래스 중복 선언

| 데이터 클래스 | 중복 정의 위치 |
|---------------|----------------|
| `SimpleProxyProfile` | `_deprecated/simple_nekobox_profile_creator.py`, `hybrid_nekobox_profile_creator.py` |
| `ProxyProfile` | `nekobox_profile_manager.py`, tests (독립 정의) |
| `ProxyServer` | `proxy_pool_manager.py`, 다른 모듈에서 유사 구조 반복 |

**권장 조치**
- `nekobox/profile_models.py` 등 단일 모듈로 이동 후 import 재정렬.
- 테스트 코드에서도 동일 모델 import 사용.

---

## 6. 로그 메시지 문자열 상수

- GUI, NekoBox, Recovery 전반에서 한국어/중국어 UI 문자열을 하드코딩하고 있어 변동 시 동시 수정 필요.
- 다국어 문자열과 좌표 정보가 코드에 직접 노출되어 있음.

**권장 조치**
- `config/nekobox_ui_selectors.json` 등 설정 파일로 분리하여 관리.
- 좌표셋 또한 디바이스 해상도별 매핑 테이블로 분리.

---

## 정리

중복 주요 원인은 **(1) 공용 유틸리티 부재**, **(2) 기능별 실험 코드 분산**, **(3) 데이터 모델 분산**으로 요약된다.  
우선순위는 ADB 헬퍼 추출 → 프로필 생성 전략 통합 → UI Automator 헬퍼 재사용화 순으로 제안한다.
