# UI 덤프 데이터셋 가이드

## 📊 개요

PhoneBoard는 UI Automator 작업 시 UI 계층 구조를 자동으로 수집하여 데이터셋화합니다.
이 데이터는 **디버깅, 패턴 학습, 좌표 최적화**에 활용됩니다.

### 목적
1. **실패 케이스 분석**: 왜 UI 요소를 찾지 못했는지 확인
2. **UI 변형 패턴 학습**: 다양한 디바이스의 UI 레이아웃 비교
3. **좌표 최적화**: 실제 UI 데이터로 최적 좌표 계산
4. **앱 업데이트 감지**: UI 구조 변경 자동 감지

---

## 📂 디렉토리 구조

```
ui_dumps/
├── nekobox/                      # NekoBox 앱
│   ├── main_screen/              # 메인 화면
│   │   ├── 20251029_160000_988954.xml
│   │   ├── 20251029_160000_988954.json  # 메타데이터
│   │   └── 20251029_160000_988954.png   # 스크린샷 (선택)
│   ├── menu_opened/              # 메뉴 열린 상태
│   ├── add_server_dialog/        # 서버 추가 다이얼로그
│   └── manual_input_screen/      # 수동 입력 화면
│
├── youtube/                      # YouTube 앱
│   ├── comment_input/
│   ├── reply_section/
│   └── search_results/
│
├── failures/                     # 실패 케이스만 모음 ⭐
│   ├── 20251029_160500_nekobox_open_menu_failed.xml
│   ├── 20251029_160500_nekobox_open_menu_failed.json
│   └── 20251029_160500_nekobox_open_menu_failed.png
│
└── metadata.json                 # 전체 데이터셋 인덱스
```

---

## 📋 메타데이터 형식

각 UI 덤프에는 JSON 메타데이터가 함께 저장됩니다:

```json
{
  "dump_id": "20251029_160000_988954",
  "timestamp": "2025-10-29T16:00:00",
  "device_id": "988954364953444545",
  "app": "nekobox",
  "screen": "main_screen",
  "ui_type": "standard",
  "resolution": "1080x1920",
  "operation": "open_menu",
  "result": "success",
  "error": null,
  "coordinates_used": {
    "menu": [1010, 182]
  },
  "method": "hybrid",
  "xml_file": "nekobox/main_screen/20251029_160000_988954.xml",
  "screenshot": "nekobox/main_screen/20251029_160000_988954.png"
}
```

### 주요 필드

| 필드 | 설명 | 예시 |
|------|------|------|
| `dump_id` | 고유 ID | `20251029_160000_988954` |
| `device_id` | 디바이스 ID | `988954364953444545` |
| `app` | 앱 이름 | `nekobox`, `youtube` |
| `screen` | 화면 이름 | `main_screen`, `menu_opened` |
| `ui_type` | UI 타입 | `standard`, `tikuultra` |
| `operation` | 수행 작업 | `open_menu`, `click_add_server` |
| `result` | 결과 | `success`, `failed` |
| `error` | 에러 메시지 | `"open_menu_failed"` |
| `method` | 사용 방법 | `hybrid`, `ui_automator`, `fixed_coordinates` |

---

## ⚙️ 설정

### config/ui_dump_config.json

```json
{
  "enabled": true,                    // UI 덤프 수집 활성화
  "save_on_success": false,           // 성공 케이스 저장 (권장: false)
  "save_on_failure": true,            // 실패 케이스 저장 (권장: true)
  "save_screenshot": true,            // 스크린샷 포함
  "max_dumps_per_screen": 100,        // 화면당 최대 저장 개수
  "auto_cleanup_days": 30,            // 자동 정리 (일)
  "base_path": "ui_dumps"             // 저장 경로
}
```

### 권장 설정

**개발 중**:
```json
{
  "enabled": true,
  "save_on_success": true,    // 모든 케이스 저장
  "save_on_failure": true,
  "save_screenshot": true
}
```

**운영 환경**:
```json
{
  "enabled": true,
  "save_on_success": false,   // 실패만 저장 (공간 절약)
  "save_on_failure": true,
  "save_screenshot": true
}
```

---

## 💻 코드 통합

### 자동 수집 (이미 통합됨)

다음 모듈에서 자동으로 UI 덤프를 수집합니다:

1. **HybridNekoBoxProfileCreator** (`src/nekobox/hybrid_nekobox_profile_creator.py`)
   - 프로필 생성 각 단계에서 자동 저장
   - 실패 시 failures/ 폴더에 저장

2. **NekoBoxVPNController** (예정)
   - VPN 연결/해제 시 UI 덤프

3. **YouTubeExecutor** (예정)
   - 댓글/답글 작성 시 UI 덤프

### 수동 수집

코드에서 직접 호출:

```python
from utils.ui_dump_collector import save_ui_dump

# 간단한 방법
save_ui_dump(
    device_id="988954364953444545",
    app="nekobox",
    screen="main_screen",
    xml_path=temp_xml_path,
    success=True,
    operation="open_menu"
)

# 상세 메타데이터 포함
save_ui_dump(
    device_id="988954364953444545",
    app="nekobox",
    screen="main_screen",
    xml_path=temp_xml_path,
    success=False,
    ui_type="tikuultra",
    operation="click_add_server",
    coordinates_used={"add_server": [667, 210]},
    method="fixed_coordinates",
    error="button not found",
    save_screenshot=True
)
```

---

## 🔍 데이터 분석

### Python으로 분석

```python
from utils.ui_dump_collector import UIDumpCollector

# 수집기 초기화
collector = UIDumpCollector()

# 통계 보기
stats = collector.get_stats()
print(stats)
# Output:
# {
#   "total": 125,
#   "success": 98,
#   "failed": 27,
#   "success_rate": "78.4%",
#   "apps": {
#     "nekobox": {"total": 85, "success": 62, "failed": 23},
#     "youtube": {"total": 40, "success": 36, "failed": 4}
#   }
# }

# 특정 앱의 덤프 가져오기
nekobox_dumps = collector.get_dumps_by_app("nekobox")

# 특정 화면의 덤프 가져오기
main_screen_dumps = collector.get_dumps_by_screen("nekobox", "main_screen")

# 실패 케이스만 가져오기
failures = collector.get_failed_dumps()
print(f"실패 케이스: {len(failures)}개")

for failure in failures:
    print(f"  - {failure['operation']}: {failure['error']}")
```

### 실패 패턴 분석

```python
# 실패가 많은 화면 찾기
from collections import Counter

failures = collector.get_failed_dumps()
failure_screens = Counter(f['screen'] for f in failures)

print("실패가 많은 화면:")
for screen, count in failure_screens.most_common(5):
    print(f"  {screen}: {count}회")
```

### UI 타입별 분석

```python
# UI 타입 분포
ui_types = Counter(
    dump.get('ui_type', 'unknown')
    for dump in collector.index['dumps']
    if dump['app'] == 'nekobox'
)

print("NekoBox UI 타입 분포:")
for ui_type, count in ui_types.items():
    print(f"  {ui_type}: {count}개")
```

---

## 🛠️ 디버깅 워크플로우

### 1. 실패 케이스 확인

```bash
# 최근 실패 케이스 보기
ls -lt ui_dumps/failures/ | head -10
```

### 2. XML 분석

```python
import xml.etree.ElementTree as ET

# 실패한 UI 덤프 읽기
tree = ET.parse('ui_dumps/failures/20251029_160500_988954.xml')
root = tree.getroot()

# 클릭 가능한 요소 찾기
clickable_elements = root.findall(".//node[@clickable='true']")
print(f"클릭 가능한 요소: {len(clickable_elements)}개")

for elem in clickable_elements:
    text = elem.get('text', '')
    desc = elem.get('content-desc', '')
    bounds = elem.get('bounds', '')
    if text or desc:
        print(f"  - {text or desc}: {bounds}")
```

### 3. 좌표 추출

```python
import re

def parse_bounds(bounds_str):
    """bounds 문자열에서 중심 좌표 추출"""
    match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds_str)
    if match:
        x1, y1, x2, y2 = map(int, match.groups())
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2
        return center_x, center_y
    return None

# "更多选项" 버튼 찾기
menu_button = root.find(".//node[@content-desc='更多选项']")
if menu_button:
    bounds = menu_button.get('bounds')
    x, y = parse_bounds(bounds)
    print(f"메뉴 버튼 좌표: ({x}, {y})")
```

### 4. 스크린샷 비교

```bash
# 실패한 케이스의 스크린샷 보기
open ui_dumps/failures/20251029_160500_988954.png
```

---

## 📈 활용 사례

### Case 1: UI 타입 자동 분류

```python
def classify_ui_type(xml_path):
    """UI 덤프에서 UI 타입 자동 감지"""
    tree = ET.parse(xml_path)
    root = tree.getroot()

    # "Tiku+ultra" 텍스트 존재 여부로 판별
    xml_str = ET.tostring(root, encoding='unicode')

    if 'Tiku+ultra' in xml_str:
        return 'tikuultra'
    else:
        return 'standard'

# 모든 덤프 자동 분류
for dump in collector.index['dumps']:
    if dump['app'] == 'nekobox' and not dump.get('ui_type'):
        xml_path = f"ui_dumps/{dump['xml_file']}"
        ui_type = classify_ui_type(xml_path)
        print(f"{dump['dump_id']}: {ui_type}")
```

### Case 2: 최적 좌표 찾기

```python
def find_best_coordinates(app, screen, element_name):
    """특정 요소의 최적 좌표 추출 (여러 덤프에서 평균)"""
    dumps = collector.get_dumps_by_screen(app, screen)

    coordinates = []
    for dump in dumps:
        if 'coordinates_used' in dump and element_name in dump['coordinates_used']:
            coords = dump['coordinates_used'][element_name]
            coordinates.append(coords)

    if coordinates:
        avg_x = sum(c[0] for c in coordinates) / len(coordinates)
        avg_y = sum(c[1] for c in coordinates) / len(coordinates)
        return int(avg_x), int(avg_y)

    return None

# 메뉴 버튼 최적 좌표
best_menu_coords = find_best_coordinates("nekobox", "main_screen", "menu")
print(f"메뉴 버튼 최적 좌표: {best_menu_coords}")
```

### Case 3: 앱 업데이트 감지

```python
def detect_ui_changes(app, screen):
    """UI 구조 변경 감지"""
    dumps = collector.get_dumps_by_screen(app, screen)

    if len(dumps) < 2:
        return "데이터 부족"

    # 최신 2개 비교
    dumps_sorted = sorted(dumps, key=lambda d: d['timestamp'], reverse=True)
    latest = dumps_sorted[0]
    previous = dumps_sorted[1]

    latest_xml = ET.parse(f"ui_dumps/{latest['xml_file']}")
    previous_xml = ET.parse(f"ui_dumps/{previous['xml_file']}")

    latest_elements = len(latest_xml.findall(".//node"))
    previous_elements = len(previous_xml.findall(".//node"))

    diff = latest_elements - previous_elements

    if abs(diff) > 10:
        return f"⚠️ UI 변경 감지: 요소 {diff}개 차이"
    else:
        return "✅ UI 변경 없음"

# 체크
print(detect_ui_changes("nekobox", "main_screen"))
```

---

## 🧹 유지보수

### 수동 정리

```python
# 30일 이상 된 덤프 자동 정리
collector._cleanup_old_dumps()
```

### 특정 앱 정리

```python
# NekoBox 덤프만 전부 삭제
import shutil

nekobox_dir = Path("ui_dumps/nekobox")
if nekobox_dir.exists():
    shutil.rmtree(nekobox_dir)
    print("NekoBox 덤프 삭제 완료")
```

### 저장 공간 확인

```bash
# 전체 크기 확인
du -sh ui_dumps/

# 앱별 크기
du -sh ui_dumps/*
```

---

## ⚠️ 주의사항

### 개인정보 보호

- UI 덤프에는 **화면에 표시된 모든 텍스트**가 포함됨
- 비밀번호, 전화번호, 이메일 등 민감 정보 포함 가능
- **git에 커밋하지 마세요** (.gitignore에 이미 추가됨)

### 저장 공간

- 실패 케이스만 저장: **약 1-2GB/월**
- 모든 케이스 저장: **약 5-10GB/월**
- 정기적으로 `auto_cleanup_days` 설정 확인

### 성능 영향

- UI 덤프 수집: **약 1-2초 추가**
- 스크린샷 포함 시: **약 3-4초 추가**
- 성능이 중요한 경우 `save_on_success=false` 권장

---

## 📚 참고 자료

- **UI Automator XML 형식**: https://developer.android.com/training/testing/ui-automator
- **XPath 쿼리**: https://www.w3schools.com/xml/xpath_intro.asp
- **ElementTree 사용법**: https://docs.python.org/3/library/xml.etree.elementtree.html

---

## 🤝 기여

새로운 분석 방법이나 활용 사례를 발견하면 이 문서를 업데이트해주세요!

**예시**:
- UI 타입 자동 분류 알고리즘 개선
- 좌표 최적화 머신러닝 모델
- 실패 패턴 자동 분석 스크립트
