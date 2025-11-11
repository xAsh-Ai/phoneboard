# NekoBox 자동화 문제 정의 및 해결 프롬프트

## 현재 문제점 정의

### 목표
Android 디바이스 (988919484344525849)의 NekoBox 앱에서 SOCKS5 프로필을 자동으로 생성
- Server: 211.254.24.43
- Port: 4020
- Username: nicegolf
- Password: 1234
- Protocol: SOCKS5

### 실패 현상
1. **텍스트 입력 실패**: 서버 주소를 입력해도 127.0.0.1(기본값)로 남아있음
2. **프로토콜 선택 실패**: SOCKS5를 선택해도 SOCKS4로 저장됨
3. **UI 탐색 실패**: 잘못된 좌표로 인해 메뉴나 다이얼로그가 엉뚱하게 열림

### 기술 환경
- Device: Samsung Galaxy SM-G9550 (Android 9)
- Device ID: 988919484344525849
- Screen Resolution: 1080x1920
- ADB Path: `C:\Program Files\Laixi\tools\platform-tools\adb.exe`
- App: NekoBox (moe.nb4a)

### 알려진 정보
1. **성공한 사례 존재**: `test_profile_creation_step_by_step.py`가 **다른 디바이스** (988954364953444545)에서 성공
2. **올바른 텍스트 입력 방법**: `adb shell 'input text "{escaped_text}"'` 형식 필요
3. **다이얼로그 입력 패턴**:
   - 필드 클릭 → 다이얼로그 중앙(540, 1000) 탭 → 텍스트 입력 → OK(796, 1182)
4. **SOCKS5 선택 좌표**: UI dump에서 확인한 bounds `[252,872][452,945]` → 중심점 (352, 909)

### 시도한 것들 (모두 실패)
1. ❌ 하드코딩된 좌표로 Menu → Add Server Config → Manual Input 경로
2. ❌ Add Profile 버튼 (889, 136) 직접 클릭 (다른 디바이스 좌표라 메뉴 열림)
3. ❌ SOCKS 드롭다운 열어서 SOCKS5 선택 (드롭다운이 닫혀버림)
4. ❌ 여러 clear_field() 방법 (backspace, Ctrl+A, select-all)
5. ❌ UI dump 기반 동적 탐색 (`nekobox_ui_navigator.py`)

### 핵심 문제
**디바이스별로 UI 좌표가 다름** - 성공한 테스트의 좌표를 그대로 사용할 수 없음

---

## LLM 해결 프롬프트

```
# NekoBox SOCKS5 프로필 자동 생성 - 디바이스별 좌표 수집 및 자동화

## 상황
Android 디바이스에서 ADB를 통해 NekoBox 앱의 SOCKS5 프로필을 자동 생성하려고 합니다.
**문제**: 다른 디바이스에서 성공한 코드의 좌표를 사용했더니 현재 디바이스에서 작동하지 않습니다.

## 목표
디바이스 988919484344525849 (1080x1920 해상도)에서 다음 정보로 SOCKS5 프로필 생성:
- Server: 211.254.24.43
- Port: 4020
- Username: nicegolf
- Password: 1234

## 제공된 정보

### 1. ADB 환경
```python
DEVICE_ID = "988919484344525849"
ADB_PATH = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
```

### 2. 올바른 텍스트 입력 방법 (검증됨)
```python
def input_text(text):
    escaped = text.replace(' ', '%s')
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "shell", f'input text "{escaped}"'])
```

### 3. 다이얼로그 입력 패턴 (검증됨)
```python
tap(field_x, field_y)      # 필드 클릭하여 다이얼로그 열기
tap(540, 1000)             # 다이얼로그 중앙 탭 (EditText 자동 선택)
input_text(value)          # 텍스트 입력 (clear 불필요)
tap(796, 1182)             # OK 버튼
```

### 4. UI 덤프 방법
```python
subprocess.run([ADB_PATH, "-s", DEVICE_ID, "shell", "uiautomator dump /sdcard/ui.xml"])
subprocess.run([ADB_PATH, "-s", DEVICE_ID, "pull", "/sdcard/ui.xml", "."])
# XML 파싱하여 bounds="[x1,y1][x2,y2]"에서 중심점 계산
```

### 5. 알려진 실패 좌표들 (현재 디바이스에서 동작 안 함)
- Menu button: (1030, 117) - 이건 맞는 것 같음
- "添加服务器配置" (Add Server Config): (667, 211) - **틀림** (에러 발생)
- "手动输入" (Manual Input): (681, 882) - **틀림** (빈 화면)
- Apply button: (856, 182) - **틀림** (메뉴 열림)

## 요청사항

**단계별 자동화 스크립트 작성해주세요:**

1. **초기 탐색**:
   - NekoBox 실행
   - UI 덤프하여 현재 화면 분석
   - 올바른 "Add Profile" 또는 "Add Server" 진입점 찾기

2. **프로필 생성 화면 진입**:
   - 올바른 메뉴 경로 찾기 (UI 덤프 기반)
   - SOCKS 프로토콜 선택 화면까지 도달
   - 각 단계마다 UI 덤프로 검증

3. **필드 입력**:
   - Server, Port, Username, Password 필드의 정확한 좌표 찾기
   - 검증된 다이얼로그 입력 패턴 사용
   - 각 입력 후 스크린샷으로 확인

4. **저장 및 검증**:
   - Apply/Save 버튼 좌표 찾기
   - 프로필 저장
   - 최종 프로필 리스트에서 생성 확인

## 제약사항
- 좌표를 하드코딩하지 말고, UI 덤프에서 동적으로 찾을 것
- 각 중요 단계마다 스크린샷 촬영하여 디버깅 가능하게 할 것
- Text/resource-id/content-desc로 요소 찾고, bounds에서 중심점 계산할 것
- SOCKS5가 기본값일 수 있으니, 불필요하게 클릭하지 말 것

## 출력 형식
완전한 Python 스크립트를 작성해주세요. 다음을 포함:
1. UI 덤프 및 요소 찾기 함수
2. 단계별 자동화 로직 (각 단계마다 UI 덤프로 다음 좌표 찾기)
3. 에러 핸들링 및 디버깅 스크린샷
4. 최종 검증 로직

스크립트는 **현재 디바이스에서 즉시 실행 가능**해야 하며, 다른 디바이스의 좌표에 의존하지 않아야 합니다.
```

---

## 추가 컨텍스트 (필요시 제공)

### 성공한 테스트 파일 위치
`test_profile_creation_step_by_step.py` - 다른 디바이스(988954364953444545)에서 성공

### 기존 시도 파일들
- `nekobox_ui_navigator.py` - UI dump 기반 탐색 시도 (부분 성공)
- `nekobox_final_correct.py` - 최근 시도 (좌표 불일치로 실패)
- `working_nekobox_automation.py` - 통합 좌표 (다른 디바이스용)

### 스크린샷 위치
`screenshots/` 디렉토리 - 각 단계별 실패 스크린샷 저장됨