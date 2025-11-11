# NekoBox Hybrid 프로필 생성기 - UI 레이아웃 차이 해결

## 🎯 문제 발견

사용자 리포트: **NekoBox UI가 디바이스마다 2가지 종류로 다름**

### 발견된 UI 변형
1. **Type 1**: 표준 "NekoBox" UI (04번 디바이스)
2. **Type 2**: "Tiku+ultra" UI (03번 디바이스)

**결과**: 같은 앱이지만 **버튼/메뉴 위치가 다름** → 고정 좌표만으로는 모든 디바이스 커버 불가능

---

## 💡 해결책: Hybrid 접근 방식

**UI Automator (범용성) + 고정 좌표 (안정성)** 결합

### 전략
```
1순위: UI Automator로 요소 찾기 시도 (동적, 범용성)
   ↓ 실패 시
2순위: 고정 좌표 패턴 1 시도
   ↓ 실패 시
3순위: 고정 좌표 패턴 2 시도
   ↓ 실패 시
4순위: 고정 좌표 패턴 3 시도
```

---

## 🔧 구현: HybridNekoBoxProfileCreator

### 파일 위치
`src/nekobox/hybrid_nekobox_profile_creator.py`

### 핵심 메서드

#### 1. `_open_menu_hybrid()` - 메뉴 열기
```python
# 방법 1: UI Automator
menu_patterns = [
    {'content-desc': '更多选项'},
    {'content-desc': 'More options'},
    {'text': '更多选项'},
    {'text': 'More options'},
]

# 방법 2: 고정 좌표 (여러 패턴)
menu_coordinates = [
    (1010, 182),  # 표준 NekoBox UI
    (940, 150),   # Tiku+ultra UI
    (1000, 200),  # 기타 해상도
]
```

#### 2. `_click_add_server_hybrid()` - 서버 추가
```python
# UI Automator 패턴
add_server_patterns = [
    {'text': '添加服务器配置'},
    {'text': 'Add server configuration'},
]

# 고정 좌표 fallback
add_server_coordinates = [
    (667, 210),   # 패턴 1
    (540, 250),   # 패턴 2
    (600, 200),   # 패턴 3
]
```

#### 3. `_input_server_details()` - 서버 정보 입력
```python
# UI 덤프로 EditText 필드 찾기
edit_fields = ui_xml.findall(".//node[@class='android.widget.EditText']")

if len(edit_fields) >= 2:
    # 동적으로 입력 필드 위치 찾아서 입력
    server_field = edit_fields[0]
    port_field = edit_fields[1]
    # bounds에서 중심점 계산하여 tap
```

---

## 📊 장점 비교

### 기존 방식 (simple_nekobox_profile_creator.py)
| 항목 | 평가 |
|------|------|
| 범용성 | ❌ 특정 UI 레이아웃에만 작동 |
| 안정성 | ✅ 좌표가 맞으면 빠르고 확실함 |
| 유지보수 | ❌ UI 변경 시 좌표 수정 필요 |
| 다양한 디바이스 | ❌ UI 변형 대응 불가 |

### Hybrid 방식 (hybrid_nekobox_profile_creator.py)
| 항목 | 평가 |
|------|------|
| 범용성 | ✅ 다양한 UI 레이아웃 대응 |
| 안정성 | ✅ Fallback으로 안정성 보장 |
| 유지보수 | ✅ 새 UI도 자동 감지 |
| 다양한 디바이스 | ✅ 2가지 이상 UI 동시 지원 |

---

## 🚀 적용 방법

### GUI 통합 완료
`gui/controllers.py`가 이미 Hybrid 방식을 사용하도록 수정됨:

```python
# Before: 고정 좌표만
from nekobox.simple_nekobox_profile_creator import SimpleNekoBoxProfileCreator

# After: Hybrid 방식
from nekobox.hybrid_nekobox_profile_creator import HybridNekoBoxProfileCreator

# 사용
creator = HybridNekoBoxProfileCreator(device_id)
success = creator.create_profile(simple_profile)
```

### 로그 출력 변경
```
[INFO] 프록시 프로필 자동 생성 중... (Hybrid 방식)
  [HYBRID] 메뉴 버튼 찾기...
    ✅ UI Automator로 메뉴 발견: (1010, 182)
    # 또는
    ⚠️ UI Automator 실패, 고정 좌표 시도...
    좌표 시도: (940, 150)
    ✅ 메뉴 열림 확인!
```

---

## 🧪 테스트 방법

### 1. Hybrid Creator 단독 테스트
```bash
python src/nekobox/hybrid_nekobox_profile_creator.py
```

### 2. GUI에서 테스트
```bash
python phoneboard.pyw
# VPN 연결 버튼 클릭
# 로그에서 "Hybrid 방식" 메시지 확인
```

### 3. 2가지 UI 타입 모두 테스트
- **Type 1 디바이스**: 표준 NekoBox UI
- **Type 2 디바이스**: Tiku+ultra UI
- 둘 다 성공해야 함!

---

## 📝 작동 흐름

### 성공 시나리오
```
1. NekoBox 실행 ✅
2. 메뉴 버튼 찾기
   → UI Automator: "更多选项" 발견 ✅
   → 클릭 성공 ✅
3. 서버 추가 버튼 찾기
   → UI Automator: "添加服务器配置" 발견 ✅
   → 클릭 성공 ✅
4. 수동 입력 클릭
   → UI Automator: "手动输入" 발견 ✅
5. 서버 정보 입력
   → EditText 필드 자동 감지 ✅
   → 서버 IP, 포트, 인증정보 입력 ✅
6. 저장 (Back 키) ✅
```

### Fallback 시나리오
```
1. NekoBox 실행 ✅
2. 메뉴 버튼 찾기
   → UI Automator: 실패 ❌
   → 고정 좌표 (1010, 182) 시도 ❌
   → 고정 좌표 (940, 150) 시도 ✅
   → 메뉴 열림 확인 ✅
3. 이하 동일...
```

---

## ⚠️ 주의 사항

### 여전히 실패할 수 있는 경우

1. **완전히 다른 해상도**
   - 현재 좌표 패턴: 1080x1920 기준
   - 해결: 더 많은 좌표 패턴 추가

2. **NekoBox 버전 차이**
   - UI 구조가 완전히 다른 경우
   - 해결: UI Automator 패턴 추가

3. **언어 설정 차이**
   - 중국어/영어 외 다른 언어
   - 해결: 더 많은 언어 패턴 추가

### 디버깅 방법

실패 시 로그 확인:
```
[HYBRID] 메뉴 버튼 찾기...
  ⚠️ UI Automator 실패, 고정 좌표 시도...
  좌표 시도: (1010, 182)
  좌표 시도: (940, 150)
  좌표 시도: (1000, 200)
  ❌ 모든 방법 실패
```

**해결**:
1. `debug_nekobox_ui.py` 실행하여 실제 UI 구조 확인
2. 버튼의 실제 좌표 찾기
3. `hybrid_nekobox_profile_creator.py`에 새 좌표 패턴 추가

---

## 🔄 향후 개선 방안

### 1. 자동 학습 시스템
```python
# 성공한 좌표를 디바이스별로 저장
device_coordinate_cache = {
    "988954364953444545": {
        "menu": (1010, 182),
        "add_server": (667, 210)
    }
}
```

### 2. 화면 해상도 자동 감지
```python
# 해상도에 따라 좌표 스케일링
def scale_coordinates(x, y, screen_width, screen_height):
    # 1080x1920 기준 좌표를 현재 해상도에 맞게 변환
    scale_x = screen_width / 1080
    scale_y = screen_height / 1920
    return int(x * scale_x), int(y * scale_y)
```

### 3. 스크린샷 기반 OCR
```python
# 버튼 텍스트를 OCR로 찾기
from PIL import Image
import pytesseract

# "添加服务器配置" 텍스트 위치를 이미지에서 찾기
```

---

## 📦 파일 구조

```
phoneboard/
├── src/
│   └── nekobox/
│       ├── hybrid_nekobox_profile_creator.py     # ✅ NEW: Hybrid 방식
│       ├── simple_nekobox_profile_creator.py     # 고정 좌표 (레거시)
│       ├── nekobox_profile_manager.py            # UI Automator (레거시)
│       └── nekobox_vpn_controller.py             # VPN 연결/해제
├── gui/
│   └── controllers.py                             # ✅ 수정됨 (Hybrid 사용)
└── NEKOBOX_HYBRID_SOLUTION.md                    # 이 문서
```

---

## ✅ 체크리스트

- [x] Hybrid 프로필 생성기 구현 완료
- [x] GUI에 Hybrid 방식 통합 완료
- [x] UI Automator + 고정 좌표 fallback 구현
- [x] 여러 좌표 패턴 지원
- [x] 로그 상세 출력 구현
- [ ] 2가지 UI 타입 모두 실제 테스트
- [ ] 16대 디바이스 전체 테스트
- [ ] VPN 연결까지 End-to-End 테스트

---

## 🎓 결론

**문제**: NekoBox UI가 디바이스마다 다름 (2가지 변형)
**해결**: UI Automator (동적) + 고정 좌표 (안정성) Hybrid 방식
**효과**: 다양한 UI 레이아웃을 하나의 코드로 지원

이제 **모든 디바이스에서 프로필 생성이 성공할 가능성**이 크게 높아졌습니다! 🚀
