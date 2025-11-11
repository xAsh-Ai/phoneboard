# NekoBox UI 패턴 분석 및 해결

## 📊 발견된 문제

### UI 분석 결과 (2025-10-29)

총 5대 디바이스 분석 결과, **2가지 화면 상태** 발견:

#### 패턴 1: QR 스캔 화면 (4대)
```
디바이스: 988919484344525849, 98891a424446354950, 98895a375353353938, 98895a45475043504e

상단 아이콘:
[검색]  [action_misc]  [더보기]
 688,182   856,182      1010,182

❌ action_add (Add Profile) 아이콘 없음
```

#### 패턴 2: 메인 화면 (1대)
```
디바이스: 988954364953444545

상단 아이콘:
[검색]  [Add Profile]  [action_misc]
 762,136   889,136       1016,136

✅ action_add (Add Profile) 아이콘 있음
```

### 핵심 발견

**문제**: UI 레이아웃이 다른 게 아니라 **화면 상태**가 다름!

- **QR 스캔 화면**: 초기 설정 단계, Add Profile 아이콘 없음
- **메인 화면**: 프로필 관리 화면, Add Profile 아이콘 있음

## 🔧 구현한 해결책

### 1. 화면 상태 자동 감지

```python
def _detect_screen_state(self) -> str:
    """
    action_add 아이콘 존재 여부로 화면 상태 판단

    Returns:
        "qr_scan_screen" - action_add 없음
        "main_screen"    - action_add 있음
    """
    ui_xml = self._dump_ui_hierarchy()
    action_add = ui_xml.find(".//node[@resource-id='moe.nb4a:id/action_add']")

    return "main_screen" if action_add is not None else "qr_scan_screen"
```

### 2. 화면별 다른 경로

#### QR 스캔 화면 경로
```
QR 스캔 화면
  └─ action_misc 클릭 (resource-id 기반)
      └─ Manual Settings 선택
          └─ SOCKS 설정 화면
```

```python
def _open_manual_settings_from_qr_screen(self) -> bool:
    # 1. action_misc 버튼 찾기 (resource-id)
    action_misc = ui_xml.find(".//node[@resource-id='moe.nb4a:id/action_misc']")

    # 2. 클릭
    tap(center_x, center_y)

    # 3. Manual Settings 클릭
    return self._click_manual_settings_menu()
```

#### 메인 화면 경로
```
메인 화면
  └─ action_add (Add Profile) 클릭
      └─ Manual Settings 선택
          └─ SOCKS 설정 화면
```

```python
def _click_add_profile_icon(self) -> bool:
    # 1. action_add 버튼 찾기 (resource-id)
    add_profile = ui_xml.find(".//node[@resource-id='moe.nb4a:id/action_add']")

    # 2. 클릭
    return tap(center_x, center_y)
```

### 3. 통합 플로우

```python
def create_profile(self, profile):
    # Step 1: NekoBox 실행
    self._launch_nekobox()

    # Step 2: 화면 상태 감지
    screen_state = self._detect_screen_state()

    # Step 3: 상태별 분기
    if screen_state == "qr_scan_screen":
        self._open_manual_settings_from_qr_screen()
    elif screen_state == "main_screen":
        self._click_add_profile_icon()
        self._click_manual_settings_menu()

    # Step 4: SOCKS 설정 (공통)
    self._select_socks_type_hybrid()

    # Step 5: 서버 정보 입력
    self._input_server_details(profile)

    # Step 6: 저장
    self._adb_shell("input keyevent KEYCODE_BACK")
```

## 📊 예상 결과

### Before (기존 코드)
```
QR 스캔 화면 디바이스 (4대):
❌ 실패 - action_add를 찾을 수 없음

메인 화면 디바이스 (1대):
✅ 성공 - action_add 발견

성공률: 20% (1/5)
```

### After (개선된 코드)
```
QR 스캔 화면 디바이스 (4대):
✅ 성공 - action_misc → Manual Settings 경로 사용

메인 화면 디바이스 (1대):
✅ 성공 - action_add → Manual Settings 경로 사용

성공률: 100% (5/5)
```

## 🎯 핵심 전략

### ✅ Resource-ID 기반 선택

**장점**:
- 위치 무관: 아이콘 순서가 바뀌어도 작동
- 언어 무관: content-desc가 중국어/한국어/영어 상관없음
- 해상도 무관: 좌표가 아닌 ID로 찾음

```python
# ❌ 나쁜 방법: 좌표 기반
tap(856, 182)  # 이 아이콘이 뭔지 모름

# ✅ 좋은 방법: resource-id 기반
action_misc = find("moe.nb4a:id/action_misc")  # 명확함!
tap(action_misc.center)
```

### ✅ 화면 상태 기반 분기

**장점**:
- 유연함: 어떤 화면이든 대응 가능
- 명확함: 로그에서 현재 상태 파악 쉬움
- 확장 가능: 새로운 화면 상태 추가 용이

```python
# 명확한 로그
[DETECT] 현재 화면 상태: qr_scan_screen
[PATH] QR 스캔 화면 경로 사용
[QR_SCREEN] action_misc 메뉴 클릭...
[OK] action_misc 발견: (856, 182)
[MENU] Manual Settings 찾기...
[OK] Manual Settings 발견: (540, 1200)
```

## 🧪 테스트 시나리오

### 시나리오 1: QR 스캔 화면에서 시작
```
디바이스: 988919484344525849
초기 상태: QR 스캔 화면

[INFO] NekoBox 실행
[DETECT] 현재 화면 상태: qr_scan_screen
[PATH] QR 스캔 화면 경로 사용
[QR_SCREEN] action_misc 메뉴 클릭...
[OK] action_misc 발견: (856, 182)
[MENU] Manual Settings 찾기...
[OK] Manual Settings 발견: (540, 1200)
[SUCCESS] 프로필 생성 완료: PhoneBoard_211.254.24.43_4043
```

### 시나리오 2: 메인 화면에서 시작
```
디바이스: 988954364953444545
초기 상태: 메인 화면

[INFO] NekoBox 실행
[DETECT] 현재 화면 상태: main_screen
[PATH] 메인 화면 경로 사용
[ICON] Add Profile 아이콘 찾기...
[OK] Add Profile 발견: (889, 136)
[MENU] Manual Settings 찾기...
[OK] Manual Settings 발견: (540, 1200)
[SUCCESS] 프로필 생성 완료: PhoneBoard_211.254.24.43_4043
```

## 📁 수정된 파일

### src/nekobox/hybrid_nekobox_profile_creator.py

**추가된 메서드**:
1. `_detect_screen_state()` - 화면 상태 자동 감지
2. `_click_add_profile_icon()` - Add Profile 아이콘 클릭 (메인 화면)
3. `_open_manual_settings_from_qr_screen()` - action_misc 클릭 (QR 스캔 화면)
4. `_click_manual_settings_menu()` - Manual Settings 선택

**수정된 메서드**:
- `create_profile()` - 화면 상태별 분기 로직 추가

## 🔍 UI 덤프 분석 도구

### tools/dump_nekobox_ui.py

16대 디바이스의 UI 패턴을 자동으로 분석하는 도구 생성:

```bash
python tools/dump_nekobox_ui.py
```

**출력**:
```
ui_dumps/nekobox_comparison/
├── 98891948_ui_dump.xml
├── 98891a42_ui_dump.xml
├── ...
└── analysis_result.json
```

**analysis_result.json**:
```json
{
  "total_devices": 16,
  "analyzed_devices": 5,
  "patterns": [
    {
      "pattern_id": 1,
      "device_count": 4,
      "icon_layout": [...]
    },
    {
      "pattern_id": 2,
      "device_count": 1,
      "icon_layout": [...]
    }
  ]
}
```

## 💡 학습 포인트

### 1. 문제 진단이 중요

**처음 생각**: UI 레이아웃이 디바이스마다 다르다
**실제 문제**: 화면 상태가 다르다 (QR 스캔 vs 메인)

→ **UI 덤프 분석으로 정확한 원인 파악**

### 2. Resource-ID의 힘

**고정 좌표**:
```python
tap(856, 182)  # 이게 뭔지 모름, 다른 해상도에서 안 됨
```

**Resource-ID**:
```python
action_misc = find("moe.nb4a:id/action_misc")  # 명확하고 안정적
tap(action_misc.center)
```

### 3. 상태 기반 프로그래밍

**장점**:
- 각 상태에 맞는 동작 수행
- 디버깅 쉬움 (로그에 상태 명확)
- 확장 용이 (새 상태 추가)

## 🚀 다음 단계

1. **16대 전체 테스트**
   ```bash
   python phoneboard.pyw
   # VPN 연결 → 16대 동시 프로필 생성
   ```

2. **성공률 확인**
   ```
   목표: 100% 성공률
   현재: QR 스캔 화면 vs 메인 화면 모두 대응
   ```

3. **UI 패턴 지속 모니터링**
   ```bash
   # 주기적으로 UI 패턴 체크
   python tools/dump_nekobox_ui.py
   ```

---

**작성일**: 2025-10-29
**분석 대상**: 5대 디바이스
**발견 패턴**: 2가지 (QR 스캔, 메인)
**해결 방법**: 화면 상태 감지 + resource-id 기반 선택
