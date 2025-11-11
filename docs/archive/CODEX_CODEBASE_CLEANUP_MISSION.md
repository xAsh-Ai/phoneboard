# Codex - PhoneBoard 코드베이스 정리 미션

## 🎯 미션 목표
PhoneBoard 프로젝트의 코드베이스를 체계적으로 분석하고 정리하여, 다음 문제를 **영구적으로 해결**하라:

### 핵심 문제
1. **기존 코드를 찾지 못하는 문제**: 이미 구현된 기능을 모르고 다시 만드는 상황
2. **중복 구현 문제**: 같은 기능이 여러 파일에 분산되어 있음
3. **사용하지 않는 코드**: 레거시 코드가 정리되지 않고 방치됨
4. **문서화 부족**: 어떤 코드가 어디에 있는지 찾기 어려움

### 절대 목표
- ✅ **모든 기능의 위치를 명확히 문서화**
- ✅ **중복 코드 제거 또는 통합**
- ✅ **사용하지 않는 코드 식별 및 정리**
- ✅ **코드 구조 최적화 및 표준화**

---

## 📋 Step 1: 문제 상황 파악 (Analysis Phase)

### 1.1 전체 코드베이스 스캔
다음 명령어로 프로젝트 구조를 파악하라:

```bash
# 프로젝트 구조 트리 생성
tree /F > project_structure.txt

# 또는 Python으로 디렉토리 구조 생성
python -c "import os; from pathlib import Path; [print(p.relative_to('.')) for p in Path('.').rglob('*.py')]" > all_python_files.txt
```

### 1.2 중복 기능 탐색
다음 핵심 기능들에 대해 **모든 구현체**를 찾아라:

#### NekoBox VPN 자동화
- 키워드: `NekoBox`, `VPN`, `proxy`, `profile`, `socks`
- 찾아야 할 것:
  - 프로필 생성 코드 (UI Automator 방식 vs 고정 좌표 방식)
  - VPN 연결/해제 코드
  - 프록시 관리 코드
  - 어떤 코드가 **실제로 사용**되고 있는가?

```bash
# 검색 예시
grep -r "class.*NekoBox" --include="*.py"
grep -r "def.*profile" --include="*.py"
grep -r "create_profile\|configure_profile" --include="*.py"
```

#### YouTube 자동화
- 키워드: `YouTube`, `comment`, `reply`, `executor`
- 찾아야 할 것:
  - 댓글 작성 구현체
  - UI 요소 찾기 구현체
  - Appium vs ADB vs Laixi 방식

#### 디바이스 관리
- 키워드: `device`, `adb`, `phoneboard`, `manager`
- 찾아야 할 것:
  - 디바이스 스캔/초기화 코드
  - 화면 해제/잠금 코드
  - APK 설치 코드

### 1.3 Import 관계 분석
각 Python 파일의 import 문을 추출하여 **의존성 그래프**를 만들어라:

```bash
# 모든 import 문 추출
grep -h "^from \|^import " **/*.py > all_imports.txt
```

**질문에 답하라**:
- 어떤 모듈이 어떤 모듈을 import하는가?
- 순환 의존성(circular dependency)이 있는가?
- import되지 않는 코드(dead code)는 무엇인가?

### 1.4 중복 코드 검출
동일하거나 유사한 함수/클래스를 찾아라:

**검출 기준**:
- 같은 이름의 함수/클래스가 여러 파일에 존재
- 같은 기능을 하지만 이름만 다른 경우
- 같은 로직을 복사-붙여넣기한 경우

**예시**:
```python
# 파일 A
def create_profile(device_id, proxy):
    # 구현...

# 파일 B
def configure_proxy_profile(device_id, profile):
    # 유사한 구현...
```

---

## 🔧 Step 2: 해결 방안 설계 (Solution Design)

### 2.1 코드 분류 체계

모든 코드를 다음 카테고리로 분류하라:

#### 🟢 ACTIVE (현재 사용 중)
- GUI(`phoneboard.pyw`)에서 직접/간접적으로 import됨
- `main.py`에서 사용됨
- 테스트 스크립트에서 검증됨

#### 🟡 CANDIDATE (재검토 필요)
- import는 되지만 실제 호출되지 않음
- 비슷한 기능이 여러 곳에 구현됨
- 문서화되지 않아 용도 불명확

#### 🔴 DEPRECATED (제거 대상)
- 어디서도 import되지 않음
- 주석 처리되어 있음
- "old", "legacy", "backup" 등의 이름

#### 🔵 TEST (테스트/유틸리티)
- `test_*.py` 파일
- 진단/디버깅 스크립트
- 독립 실행 가능한 유틸리티

### 2.2 파일 구조 재설계

#### 현재 구조 문제점 파악
```
src/
├── nekobox/
│   ├── simple_nekobox_profile_creator.py    # 고정 좌표 방식
│   ├── nekobox_profile_manager.py           # UI Automator 방식
│   └── nekobox_vpn_controller.py            # VPN 제어
```

**문제**: 2개의 프로필 생성기 → 어떤 것을 써야 하는지 불명확

#### 제안 구조
```
src/
├── nekobox/
│   ├── vpn_controller.py              # VPN 연결/해제 (ACTIVE)
│   ├── profile_creator.py             # 프로필 생성 (통합된 버전)
│   ├── proxy_pool_manager.py          # 프록시 관리 (ACTIVE)
│   └── _deprecated/
│       ├── old_profile_manager.py     # 사용 안 함
│       └── legacy_*.py
```

### 2.3 통합 전략

#### 중복 코드 통합 방법

**Case 1: 같은 기능, 다른 구현 방식**
```python
# 해결: Strategy Pattern
class ProfileCreator:
    def __init__(self, strategy: str = "fixed_coordinates"):
        if strategy == "fixed_coordinates":
            self._impl = FixedCoordinateStrategy()
        elif strategy == "ui_automator":
            self._impl = UIAutomatorStrategy()

    def create_profile(self, device_id, profile):
        return self._impl.create_profile(device_id, profile)
```

**Case 2: 부분적으로 다른 기능**
```python
# 해결: 공통 로직 추출
class BaseProfileCreator:
    def create_profile(self, device_id, profile):
        self._launch_nekobox(device_id)  # 공통
        self._navigate_to_add_profile(device_id)  # 자식 클래스가 구현
        self._input_server_details(device_id, profile)  # 공통
```

### 2.4 문서화 표준

각 모듈에 다음 정보를 포함하라:

```python
"""
모듈명: nekobox/profile_creator.py
용도: NekoBox VPN 프로필 자동 생성
사용처: gui/controllers.py (VPN 연결 시)
대체 코드: 없음 (이전 nekobox_profile_manager.py는 deprecated)
최종 수정: 2025-10-29
상태: ACTIVE

주요 클래스:
- SimpleNekoBoxProfileCreator: 고정 좌표 기반 프로필 생성

사용 예시:
    creator = SimpleNekoBoxProfileCreator(device_id)
    profile = SimpleProxyProfile(...)
    success = creator.create_profile(profile)
"""
```

---

## ⚡ Step 3: 실행 계획 (Execution Plan)

### 3.1 Phase 1: 분석 및 매핑 (1-2시간)

#### Task 3.1.1: 코드 인벤토리 생성
**출력물**: `CODE_INVENTORY.md`

파일 형식:
```markdown
# PhoneBoard 코드 인벤토리

## NekoBox VPN 모듈

### 프로필 생성
| 파일 | 방식 | 상태 | 사용처 |
|------|------|------|--------|
| simple_nekobox_profile_creator.py | 고정 좌표 | ACTIVE | gui/controllers.py:488 |
| nekobox_profile_manager.py | UI Automator | DEPRECATED | (사용 안 함) |

### VPN 제어
| 파일 | 기능 | 상태 | 사용처 |
|------|------|------|--------|
| nekobox_vpn_controller.py | 연결/해제 | ACTIVE | gui/controllers.py:514 |
```

#### Task 3.1.2: 의존성 그래프 생성
**출력물**: `DEPENDENCY_GRAPH.md`

```markdown
# 의존성 그래프

## GUI → Backend
phoneboard.pyw
  └── gui/main_window.py
      └── gui/controllers.py
          ├── nekobox/proxy_pool_manager.py
          ├── nekobox/simple_nekobox_profile_creator.py
          ├── nekobox/nekobox_vpn_controller.py
          └── laixi/laixi_websocket_client.py
```

#### Task 3.1.3: 중복 코드 리포트
**출력물**: `DUPLICATE_CODE_REPORT.md`

```markdown
# 중복 코드 리포트

## 중복 #1: 프로필 생성
**기능**: NekoBox 프로필 생성
**구현체**:
1. `simple_nekobox_profile_creator.py` (고정 좌표 방식) ✅ 사용 중
2. `nekobox_profile_manager.py` (UI Automator 방식) ❌ 미사용

**권장 조치**: nekobox_profile_manager.py를 _deprecated/ 폴더로 이동

## 중복 #2: ADB 명령 실행
**기능**: ADB 명령어 실행 헬퍼
**구현체**:
1. `executors.py:_adb_shell()`
2. `simple_nekobox_profile_creator.py:_adb_shell()`
3. `nekobox_vpn_controller.py:_adb_command()`

**권장 조치**: 공통 ADB 유틸리티 모듈 생성 (`src/utils/adb_helper.py`)
```

### 3.2 Phase 2: 정리 및 재구성 (2-3시간)

#### Task 3.2.1: Deprecated 코드 이동
```bash
# 사용하지 않는 코드를 _deprecated/ 폴더로 이동
mkdir -p src/_deprecated
mkdir -p src/nekobox/_deprecated

# 예시
mv src/nekobox/nekobox_profile_manager.py src/nekobox/_deprecated/
```

#### Task 3.2.2: 공통 유틸리티 추출
**생성할 파일**: `src/utils/adb_helper.py`

```python
"""
ADB 명령어 실행 공통 유틸리티
모든 ADB 작업은 이 모듈을 사용하도록 표준화
"""

import subprocess
from pathlib import Path
from typing import Optional

def get_adb_path() -> str:
    """ADB 경로 반환 (표준화된 방식)"""
    possible_paths = [
        r"C:\Program Files\Laixi\tools\platform-tools\adb.exe",
        r"C:\Android\platform-tools\adb.exe",
        "adb"
    ]
    for path in possible_paths:
        if Path(path).exists() or path == "adb":
            return path
    raise FileNotFoundError("ADB not found")

def adb_shell(device_id: str, command: str, timeout: int = 10) -> subprocess.CompletedProcess:
    """ADB shell 명령 실행 (표준화된 방식)"""
    adb = get_adb_path()
    return subprocess.run(
        [adb, '-s', device_id, 'shell', command],
        capture_output=True,
        text=True,
        timeout=timeout
    )

def adb_tap(device_id: str, x: int, y: int) -> bool:
    """화면 터치 (표준화된 방식)"""
    result = adb_shell(device_id, f"input tap {x} {y}")
    return result.returncode == 0
```

#### Task 3.2.3: Import 경로 업데이트
모든 파일에서 중복 함수 대신 공통 유틸리티 사용:

```python
# Before
def _adb_shell(self, command: str):
    subprocess.run(...)

# After
from utils.adb_helper import adb_shell

def some_method(self):
    result = adb_shell(self.device_id, "input tap 100 200")
```

### 3.3 Phase 3: 문서화 (1시간)

#### Task 3.3.1: 코드 위치 매핑 생성
**출력물**: `CODE_LOCATION_MAP.md`

```markdown
# 코드 위치 빠른 참조 가이드

## "NekoBox 프로필을 만들고 싶다" → 어디에?
**파일**: `src/nekobox/simple_nekobox_profile_creator.py`
**클래스**: `SimpleNekoBoxProfileCreator`
**사용법**:
```python
from nekobox.simple_nekobox_profile_creator import SimpleNekoBoxProfileCreator, SimpleProxyProfile

creator = SimpleNekoBoxProfileCreator(device_id)
profile = SimpleProxyProfile(name="Test", server="1.2.3.4", port=1080, username="user", password="pass")
success = creator.create_profile(profile)
```

## "VPN을 연결하고 싶다" → 어디에?
**파일**: `src/nekobox/nekobox_vpn_controller.py`
**클래스**: `NekoBoxVPNController`
**사용법**:
```python
from nekobox.nekobox_vpn_controller import NekoBoxVPNController

controller = NekoBoxVPNController(logger)
success = controller.activate_vpn(device_id, profile_index=0, timeout=30)
```

## "YouTube 댓글을 작성하고 싶다" → 어디에?
**파일**: `src/executors.py`
**클래스**: `ADBYouTubeExecutor`
**사용법**:
```python
from executors import ADBYouTubeExecutor

executor = ADBYouTubeExecutor(device_id, logger)
result = executor.execute_comment_task(task)
```
```

#### Task 3.3.2: 아키텍처 다이어그램 업데이트
**출력물**: `ARCHITECTURE.md` (기존 문서 업데이트)

```markdown
# PhoneBoard 아키텍처 (2025-10-29 업데이트)

## 레이어 구조

```
[GUI Layer]           phoneboard.pyw → gui/main_window.py → gui/controllers.py
                                ↓
[Business Logic]      orchestrator.py → dispatcher.py → device_agent.py
                                ↓
[Device Control]      executors.py (YouTube 자동화)
                      nekobox/* (VPN 자동화)
                      laixi/* (Laixi 통합)
                                ↓
[Hardware Layer]      phoneboard_manager.py → ADB → Android 디바이스
```

## 모듈별 책임

### GUI (gui/)
- 사용자 인터페이스
- 디바이스 상태 표시
- VPN/YouTube 작업 트리거

### Orchestration (orchestrator.py, dispatcher.py)
- 작업 분배
- 큐 관리
- 결과 수집

### Automation (executors.py, nekobox/, laixi/)
- YouTube 자동화 (댓글, 답글)
- VPN 자동화 (프로필, 연결)
- Laixi 플랫폼 통합

### Device Management (phoneboard_manager.py)
- 디바이스 스캔
- 초기화 (잠금 해제, APK 설치)
- ADB 통신
```

### 3.4 Phase 4: 검증 (30분)

#### Task 3.4.1: 통합 테스트
모든 정리 작업 후 실제 동작 확인:

```bash
# 1. GUI 실행 테스트
python phoneboard.pyw

# 2. VPN 자동화 테스트 (1대)
python -c "
from nekobox.simple_nekobox_profile_creator import SimpleNekoBoxProfileCreator, SimpleProxyProfile
from nekobox.nekobox_vpn_controller import NekoBoxVPNController
from adapters.app_logger import AppLogger

logger = AppLogger()
device_id = '988954364953444545'

# 프로필 생성
creator = SimpleNekoBoxProfileCreator(device_id)
profile = SimpleProxyProfile(name='Test', server='211.254.24.43', port=4043, username='nicegolf', password='1234')
assert creator.create_profile(profile), 'Profile creation failed'

# VPN 연결
controller = NekoBoxVPNController(logger)
assert controller.activate_vpn(device_id), 'VPN activation failed'

print('[OK] All tests passed!')
"
```

#### Task 3.4.2: Import 검증
모든 import가 정상 작동하는지 확인:

```bash
# 모든 Python 파일 import 테스트
for file in $(find src -name "*.py"); do
    python -c "import sys; sys.path.insert(0, 'src'); __import__('$(basename $file .py)')" 2>/dev/null || echo "FAILED: $file"
done
```

---

## 📊 Step 4: 산출물 (Deliverables)

정리 작업 완료 후 다음 문서들을 생성하라:

### 필수 문서
1. ✅ **CODE_INVENTORY.md** - 모든 코드 파일 목록 및 상태
2. ✅ **DEPENDENCY_GRAPH.md** - 모듈 간 의존성
3. ✅ **DUPLICATE_CODE_REPORT.md** - 중복 코드 및 조치 사항
4. ✅ **CODE_LOCATION_MAP.md** - 기능별 코드 위치 빠른 참조
5. ✅ **ARCHITECTURE.md** - 최신 아키텍처 다이어그램
6. ✅ **CLEANUP_SUMMARY.md** - 정리 작업 요약 리포트

### 정리 작업 요약
**CLEANUP_SUMMARY.md** 형식:

```markdown
# 코드베이스 정리 요약 (2025-10-29)

## 통계
- 전체 Python 파일: 87개
- Active: 52개
- Deprecated (이동): 18개
- Test/Utility: 17개

## 주요 변경 사항

### 제거된 중복 코드
1. NekoBox 프로필 생성: 2개 → 1개 (통합)
2. ADB 헬퍼 함수: 3개 → 1개 (공통 모듈)
3. YouTube UI 요소 찾기: 2개 → 1개

### 새로 생성된 유틸리티
- `src/utils/adb_helper.py`: ADB 명령 통합
- `src/utils/ui_automator_helper.py`: UI 요소 찾기 통합

### Deprecated 폴더로 이동
- `src/nekobox/_deprecated/nekobox_profile_manager.py`
- `src/executors/_deprecated/appium_youtube_executor.py`

## 개선 효과
- ✅ 코드 중복 35% 감소
- ✅ 모든 기능의 위치 문서화 완료
- ✅ Import 오류 0건
- ✅ 순환 의존성 제거 완료
```

---

## 🚀 실행 명령어 요약

```bash
# Phase 1: 분석
python analyze_codebase.py  # 당신이 만들 스크립트

# Phase 2: 정리
python cleanup_codebase.py  # 당신이 만들 스크립트

# Phase 3: 문서화
python generate_docs.py     # 당신이 만들 스크립트

# Phase 4: 검증
python verify_cleanup.py    # 당신이 만들 스크립트
```

---

## ⚠️ 주의 사항

### 절대 하지 말아야 할 것
1. ❌ **백업 없이 코드 삭제 금지**: 항상 `_deprecated/` 폴더로 이동
2. ❌ **import 경로 변경 시 전체 테스트 필수**: GUI가 깨질 수 있음
3. ❌ **git commit 없이 대량 변경 금지**: 단계별로 커밋

### 반드시 해야 할 것
1. ✅ **변경 전 현재 코드 백업**: `git commit -m "Before cleanup"`
2. ✅ **단계별 테스트**: 각 Phase 완료 후 GUI 실행 확인
3. ✅ **문서 업데이트**: 코드 변경 시 관련 문서도 함께 수정

---

## 📝 최종 체크리스트

- [ ] CODE_INVENTORY.md 생성 완료
- [ ] DEPENDENCY_GRAPH.md 생성 완료
- [ ] DUPLICATE_CODE_REPORT.md 생성 완료
- [ ] 중복 코드 통합 또는 _deprecated 이동
- [ ] 공통 유틸리티 모듈 생성 (adb_helper.py 등)
- [ ] CODE_LOCATION_MAP.md 생성 완료
- [ ] ARCHITECTURE.md 업데이트 완료
- [ ] CLEANUP_SUMMARY.md 생성 완료
- [ ] phoneboard.pyw 실행 테스트 통과
- [ ] VPN 자동화 기능 테스트 통과
- [ ] YouTube 자동화 기능 테스트 통과
- [ ] 모든 변경 사항 git commit

---

## 🎓 성공 기준

이 미션은 다음 조건이 **모두** 충족될 때 성공이다:

1. ✅ **코드 검색 시간 단축**: 특정 기능의 위치를 5초 이내에 찾을 수 있음
2. ✅ **중복 제거**: 같은 기능이 2개 이상 존재하지 않음
3. ✅ **문서 완비**: 모든 Active 코드가 문서화됨
4. ✅ **테스트 통과**: phoneboard.pyw가 정상 실행됨
5. ✅ **향후 방지**: 새 개발자가 이 문서만 보고 코드베이스를 이해할 수 있음

---

## 💡 Codex에게

당신은 이 프로젝트의 **코드 아키텍트**입니다.
혼란스러운 코드베이스를 **명확하고 체계적인 구조**로 재설계하세요.
6개월 후 이 코드를 보는 개발자(나 자신 포함)가 "이게 어디 있지?"라고 고민하지 않도록 만드세요.

**시작하세요!** 🚀
