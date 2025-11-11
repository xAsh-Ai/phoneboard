# NekoBox 다중 UI 버전 대응 가이드

## 개요

NekoBox 앱에는 2가지 UI 버전이 존재하며, 각 버전마다 UI 구조와 엘리먼트 배치가 다릅니다. 이 시스템은 자동으로 UI 버전을 감지하고 적절한 자동화 전략을 적용하여 프로필 생성 성공률을 높입니다.

## 주요 기능

### 1. 자동 UI 버전 감지
- **UIVersionDetector**: UI 덤프를 분석하여 버전을 자동 식별
- **버전 캐싱**: 디바이스별 버전 정보를 캐시하여 반복 감지 방지
- **2가지 버전 지원**:
  - **Version 1**: ViewPager 기반 구버전 UI
  - **Version 2**: RecyclerView 기반 신버전 UI

### 2. Strategy 패턴 기반 자동화
- **UIAutomationStrategy**: 버전별 자동화 로직 분리
- **UIVersion1Strategy**: 버전1 전용 자동화
- **UIVersion2Strategy**: 버전2 전용 자동화
- **다중 Selector Fallback**: 각 단계마다 여러 패턴 시도

### 3. 강화된 UI 엘리먼트 탐색
- 동적 UI 덤프 분석
- Resource ID, Content-Desc, Text 다중 패턴 매칭
- Fallback 체인으로 실패율 최소화
- 최후 수단으로만 좌표 기반 클릭 사용

## 사용 방법

### 1단계: UI 덤프 수집 (선택사항)

연결된 모든 디바이스에서 UI 구조를 수집하여 버전 차이를 분석합니다.

```bash
python collect_nekobox_ui_dumps.py
```

**출력**:
- `ui_dumps/device_dumps/nekobox_main_*.xml` - 각 디바이스의 UI 덤프
- `ui_dumps/device_dumps/nekobox_main_*.png` - 스크린샷

### 2단계: UI 버전 분석 (선택사항)

수집된 UI 덤프를 분석하여 버전별 특징을 식별합니다.

```bash
python analyze_ui_versions.py
```

**출력**:
- 버전별 디바이스 분류
- Resource ID 차이점
- 텍스트 차이점
- `ui_version_analysis.json` - 분석 결과 JSON

### 3단계: 자동 프로필 구성

새로운 버전 감지 시스템을 사용하여 프로필을 자동 구성합니다.

```python
from nekobox.nekobox_profile_manager_v2 import NekoBoxProfileManagerV2
from nekobox.ui_strategies import ProxyProfile
from adapters.app_logger import AppLogger

logger = AppLogger()
manager = NekoBoxProfileManagerV2(logger)

# 프로필 정의
profile = ProxyProfile(
    name="MyProxy",
    proxy_type="socks",
    server="211.254.24.120",
    port=4020,
    username="nicegolf",
    password="1234"
)

# 단일 디바이스
success = manager.configure_proxy_profile(device_id, profile)

# 모든 디바이스
results = manager.configure_all_devices(device_ids, profile)
```

### 4단계: 테스트 실행

전체 시스템을 테스트하고 성공률을 확인합니다.

```bash
python test_multi_version_nekobox.py
```

**테스트 내용**:
1. 모든 디바이스의 UI 버전 자동 감지
2. 버전별 프로필 생성 테스트
3. 버전별 성공률 통계

## 파일 구조

```
phoneboard/
├── src/nekobox/
│   ├── ui_version_detector.py         # UI 버전 감지기
│   ├── ui_strategies.py               # 버전별 자동화 전략
│   ├── nekobox_profile_manager_v2.py  # 새로운 프로필 매니저
│   └── nekobox_profile_manager.py     # 기존 프로필 매니저 (레거시)
│
├── collect_nekobox_ui_dumps.py        # UI 덤프 수집 유틸
├── analyze_ui_versions.py             # UI 버전 분석 스크립트
├── test_multi_version_nekobox.py      # 통합 테스트 스크립트
│
└── ui_dumps/
    └── device_dumps/                   # 수집된 UI 덤프
```

## 버전 감지 메커니즘

### 감지 기준

#### Version 1 특징
- `moe.nb4a:id/group_pager` 존재 (ViewPager)
- `moe.nb4a:id/fab` 존재 (FAB 버튼)
- "更多选项" 또는 "More options" content-desc

#### Version 2 특징
- `moe.nb4a:id/profiles_list` 존재
- `moe.nb4a:id/toolbar` 존재
- RecyclerView 기반 레이아웃

### 감지 프로세스

1. UI 덤프 생성: `uiautomator dump`
2. XML 파싱 및 특징 추출
3. 패턴 매칭으로 버전 식별
4. 캐시에 저장하여 재사용

## 자동화 전략

### 공통 단계

1. NekoBox 앱 실행
2. UI 버전 감지
3. 적절한 전략 선택
4. 프로필 추가 메뉴 열기
5. Manual Input 선택
6. 프록시 타입 선택 (SOCKS/HTTP)
7. 서버 정보 입력 (IP, Port, 인증)
8. 프로필 저장

### 버전별 차이

#### Version 1 전략
- 우측 상단 메뉴 (更多选项) 클릭
- 서브메뉴에서 "添加服务器配置" 선택
- 표준 입력 필드 탐색

#### Version 2 전략
- 다른 위치의 추가 버튼 클릭
- 변경된 메뉴 구조 대응
- 레이아웃 차이 반영

### Fallback 체인

각 단계마다 다음 순서로 시도:

1. **Resource ID 매칭**
2. **Content-Desc 매칭**
3. **Text 매칭**
4. **Hint 매칭**
5. **좌표 기반 클릭** (최후 수단)

## 문제 해결

### UI 덤프 타임아웃

**증상**: `uiautomator dump` 명령이 응답 없음

**해결**:
```bash
# UIAutomator 프로세스 종료
adb -s <device_id> shell "ps | grep uiautomator | awk '{print $2}' | xargs kill"

# 디바이스 재부팅
adb -s <device_id> reboot
```

### 버전 감지 실패

**증상**: `UIVersion.UNKNOWN` 반환

**해결**:
1. UI 덤프 수동 확인:
   ```bash
   adb -s <device_id> shell uiautomator dump /sdcard/window_dump.xml
   adb -s <device_id> pull /sdcard/window_dump.xml
   ```

2. 버전 캐시 초기화:
   ```python
   manager.clear_version_cache(device_id)
   ```

3. 새로운 버전 패턴 추가:
   - `ui_version_detector.py`의 `version_patterns` 수정

### 프로필 생성 실패

**증상**: 특정 단계에서 실패

**해결**:

1. **스크린샷 확인**:
   ```bash
   adb -s <device_id> shell screencap -p /sdcard/debug.png
   adb -s <device_id> pull /sdcard/debug.png
   ```

2. **UI 덤프로 엘리먼트 확인**:
   ```bash
   adb -s <device_id> shell uiautomator dump /sdcard/window_dump.xml
   adb -s <device_id> pull /sdcard/window_dump.xml
   ```

3. **로그 확인**:
   - 실패 단계 식별
   - 사용된 selector 패턴 확인
   - fallback이 동작했는지 확인

4. **새로운 selector 추가**:
   - `ui_strategies.py`의 해당 메서드에 패턴 추가

## 성능 최적화

### 버전 캐싱

디바이스별 UI 버전은 한 번만 감지하고 캐시에 저장:

```python
# 자동으로 캐시 사용됨
manager.configure_proxy_profile(device_id, profile)

# 수동 캐시 초기화 (UI 업데이트 후)
manager.clear_version_cache(device_id)
```

### 병렬 처리 (향후 개선)

현재는 순차 처리이지만, 향후 병렬 처리 지원 예정:

```python
# 현재 (순차)
for device_id in device_ids:
    manager.configure_proxy_profile(device_id, profile)

# 향후 (병렬)
results = manager.configure_all_devices_parallel(device_ids, profile)
```

## 확장 가이드

### 새로운 UI 버전 추가

1. **UIVersion enum 확장** (`ui_version_detector.py`):
   ```python
   class UIVersion(Enum):
       VERSION_1 = "v1"
       VERSION_2 = "v2"
       VERSION_3 = "v3"  # 새 버전
   ```

2. **감지 패턴 추가**:
   ```python
   self.version_patterns[UIVersion.VERSION_3] = {
       'required_ids': ['new_id_1', 'new_id_2'],
       'required_texts': ['new_text'],
   }
   ```

3. **전략 클래스 구현** (`ui_strategies.py`):
   ```python
   class UIVersion3Strategy(UIAutomationStrategy):
       def open_add_profile_menu(self) -> bool:
           # 버전3 전용 로직
           pass
   ```

4. **전략 팩토리 수정**:
   ```python
   def create_strategy(version, device_id, logger):
       if version == UIVersion.VERSION_3:
           return UIVersion3Strategy(device_id, logger)
   ```

### 새로운 자동화 단계 추가

기존 전략 클래스에 메서드 추가:

```python
class UIAutomationStrategy(ABC):
    @abstractmethod
    def enable_proxy(self) -> bool:
        """프록시 활성화 (새 단계)"""
        pass
```

## 참고 자료

- [NekoBox GitHub](https://github.com/MatsuriDayo/NekoBoxForAndroid)
- [UIAutomator 문서](https://developer.android.com/training/testing/ui-automator)
- [ADB 명령어 레퍼런스](https://developer.android.com/studio/command-line/adb)

## 라이센스

MIT License - 자유롭게 사용 및 수정 가능