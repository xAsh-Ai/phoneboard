# NekoBox SOCKS5 프로필 자동화 - 완전 분석 및 검증 프롬프트

## 1. 문제 정의

### 목표
Android 디바이스 `988919484344525849`에서 NekoBox 앱을 통해 SOCKS5 프로필을 자동으로 생성:
- **Server**: 211.254.24.43
- **Port**: 4020
- **Username**: nicegolf
- **Password**: 1234

### 핵심 문제
1. **텍스트 입력 실패**: Server 주소를 입력해도 127.0.0.1로 유지됨
2. **UI 탐색 실패**: 올바른 메뉴/버튼을 찾지 못함
3. **좌표 불일치**: 다른 디바이스 좌표 사용으로 실패
4. **화면 회전 문제**: Landscape/Portrait 모드 차이로 좌표 변경

### 현재 상태
- 프로필은 생성되었으나 여전히 127.0.0.1:1080으로 표시됨
- 실제 입력값(211.254.24.43:4020)이 적용되었는지 확인 불가
- **검증 필요**: 프로필 상세 화면 진입하여 실제 설정값 확인

## 2. 환경 정보

### 디바이스
- ID: 988919484344525849
- 모델: Samsung Galaxy SM-G9550 (dream2qltezc)
- OS: Android 9 (SDK 28)
- 해상도: 1080x1920 (Portrait), 1920x1080 (Landscape)

### 도구
- ADB: `C:\Program Files\Laixi\tools\platform-tools\adb.exe`
- Python: uiautomator2, subprocess
- MCP: adb-mcp, @modelcontextprotocol/inspector

## 3. 시도한 방법들

### 방법 1: 하드코딩 좌표 (실패)
**파일**: `nekobox_final_correct.py`

```python
# 문제: test_profile_creation_step_by_step.py의 좌표 사용
# 988954364953444545 디바이스 좌표 ≠ 988919484344525849 디바이스 좌표

tap(889, 136)  # Add Profile - 잘못된 위치 클릭
tap(681, 882)  # Manual Input - 다른 화면 열림
tap(253, 821)  # Server field
input_text("211.254.24.43")  # 입력했으나 127.0.0.1 유지
```

**실패 원인**:
- 디바이스별 UI 좌표 차이
- 텍스트 클리어 실패 (기존값 삭제 안됨)

### 방법 2: UI 덤프 기반 좌표 (부분 성공)
**파일**: `nekobox_ui_navigator.py`

```python
# UI Automator 덤프로 실제 좌표 추출
adb_shell("uiautomator dump /sdcard/window_dump.xml")
# bounds="[252,872][452,945]" → center (352, 909)

# 문제: 화면 회전 상태 미확인
# Landscape 좌표를 Portrait에 적용하여 실패
```

**실패 원인**:
- 화면 회전 상태 체크 안함
- Landscape 덤프 → Portrait 적용 시도

### 방법 3: uiautomator2 선택자 (부분 성공)
**파일**: `nekobox_uiautomator2_test.py`

```python
import uiautomator2 as u2
d = u2.connect('988919484344525849')

# 선택자 시도
d(text="SOCKS").click()  # 성공
d(resourceId="moe.nb4a:id/action_apply").click()  # 실패

# 텍스트 입력
d.send_keys(SERVER_IP, clear=True)  # clear 작동 안함
```

**성공**: SOCKS 옵션 선택 성공
**실패**: 텍스트 입력, Apply 버튼 찾기

### 방법 4: MCP + Portrait 고정 (최종)
**파일**: `nekobox_portrait_fixed.py`

```python
import uiautomator2 as u2

d = u2.connect('988919484344525849')

# 핵심: 화면 방향 고정
d.set_orientation('n')  # Natural (Portrait)
d.freeze_rotation(True)

# Dialog 입력 패턴 발견
def dialog_input(field_coords, text):
    d.click(*field_coords)      # 필드 클릭
    time.sleep(0.5)
    d.click(540, 960)            # 다이얼로그 중앙 클릭 (EditText 자동 포커스)
    time.sleep(0.3)

    # ADB shell로 직접 입력
    escaped = text.replace(' ', '%s')
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "shell", f'input text "{escaped}"'])

    time.sleep(0.3)
    d.click(640, 1200)           # OK 버튼
    time.sleep(1)

# 사용
dialog_input((270, 700), "211.254.24.43")  # Server
dialog_input((270, 820), "4020")            # Port
dialog_input((270, 940), "nicegolf")        # Username
dialog_input((270, 1060), "1234")           # Password
```

**성공**: 자동화 완료, "添加服务器配置" 토스트 메시지 표시
**미검증**: 실제 프로필 설정값 확인 필요

## 4. 발견된 패턴

### Dialog 입력 메커니즘
NekoBox는 필드 클릭 시 다이얼로그를 띄우고, 다이얼로그 중앙을 클릭하면 EditText가 자동 포커스됨:

```
1. 필드 클릭 (예: Server)
   → 다이얼로그 팝업
2. 다이얼로그 중앙 (540, 960) 클릭
   → EditText 자동 포커스
3. ADB shell input text
   → 텍스트 입력 (기존값 위에 추가)
4. OK 버튼 (640, 1200) 클릭
   → 다이얼로그 닫힘
```

### Portrait 모드 좌표 (1080x1920)
```python
ADD_PROFILE = (950, 130)    # + 버튼 (우측 상단)
SOCKS_OPTION = (540, 360)   # SOCKS 메뉴 항목

# 입력 필드
SERVER_FIELD = (270, 700)
PORT_FIELD = (270, 820)
USERNAME_FIELD = (270, 940)
PASSWORD_FIELD = (270, 1060)

# 다이얼로그
DIALOG_CENTER = (540, 960)  # EditText 포커스용
OK_BUTTON = (640, 1200)

# 저장
APPLY_BUTTON = (950, 130)   # 체크마크 (우측 상단)
```

## 5. 남은 문제

### 검증 실패
메인 화면에서 프로필이 여전히 `127.0.0.1:1080`으로 표시됨:
- 이것이 **화면 표시 버그**인지
- 실제 설정값이 **적용되지 않았는지** 불명확

### 프로필 상세 확인 실패
편집 아이콘 클릭 시도:
```python
d.click(490, 295)  # 편집 아이콘 - 반응 없음
d.long_click(410, 340, 1.5)  # 롱프레스 - 반응 없음
```

모두 실패하여 실제 설정값 확인 불가

## 6. 검증 프롬프트

---

# Claude Code 검증용 프롬프트

```
NekoBox SOCKS5 프로필 자동화를 검증해줘.

## 환경
- 디바이스: 988919484344525849
- ADB 경로: C:\Program Files\Laixi\tools\platform-tools\adb.exe
- 작업 디렉토리: c:\Users\nhyun\OneDrive\바탕 화면\phoneboard

## 목표
NekoBox 앱에서 SOCKS5 프로필이 다음 값으로 정확히 생성되었는지 확인:
- Server: 211.254.24.43
- Port: 4020
- Username: nicegolf
- Password: 1234

## 현재 상태
nekobox_portrait_fixed.py 실행 완료. 메인 화면에 프로필이 보이지만 "127.0.0.1:1080"으로 표시됨.

## 요청사항

1. **프로필 상세 정보 확인**
   - 메인 화면 UI 덤프 분석
   - 프로필 편집 화면 진입 방법 찾기
   - 실제 Server/Port/Username/Password 값 확인

2. **가능한 방법들**

   **A. UI 탐색**
   - 편집 아이콘 정확한 좌표 찾기
   - 프로필 카드 클릭 방법 확인
   - 메뉴 옵션 (Edit/Settings) 탐색

   **B. 설정 파일 직접 읽기**
   ```bash
   adb -s 988919484344525849 shell "ls -la /data/data/moe.nb4a/files/"
   adb -s 988919484344525849 shell "cat /data/data/moe.nb4a/files/*.json"
   ```

   **C. 실제 연결 테스트**
   - NekoBox에서 프로필 활성화
   - 프록시 연결 확인
   - IP 주소로 실제 사용 서버 검증

3. **최종 판단**
   - 프로필 생성 성공/실패 여부
   - 실패 시: 어느 단계에서 문제 발생했는지 파악
   - 성공 시: 왜 화면에 127.0.0.1:1080으로 보이는지 설명

## 제약사항
- 디바이스는 Portrait 모드 (1080x1920)로 고정됨
- NekoBox 앱은 이미 실행 중
- 프로필은 1개만 존재 (SOCKS4A로 표시됨)

## 기대 출력
1. 실제 프로필 설정값 (Server, Port, Username, Password)
2. 검증 결과: SUCCESS 또는 FAILED
3. 실패 시 원인 분석 및 해결 방법
```

---

## 7. 예상되는 원인들

### 가설 1: 화면 표시 버그
NekoBox가 메인 화면에서 **프로필 요약**을 보여줄 때 기본값(127.0.0.1:1080)을 표시하고, 실제 설정은 정상적으로 저장되었을 가능성.

**검증 방법**: 프로필 편집 화면 진입 또는 설정 파일 확인

### 가설 2: 프로필 타입 문제
"SOCKS4A"로 표시되는데, 우리가 원한 것은 "SOCKS5". 프로필 타입 선택이 잘못되었을 가능성.

**검증 방법**: UI 덤프로 프로토콜 선택 필드 확인

### 가설 3: 입력 실패 + 기본값 저장
텍스트 입력이 실제로 적용되지 않고, 기본 SOCKS 프로필(127.0.0.1:1080)만 생성되었을 가능성.

**검증 방법**:
```bash
adb shell "cat /data/data/moe.nb4a/files/configs/*.json" | grep -E "(server|port|username|password)"
```

### 가설 4: Apply 버튼 누락
저장 버튼을 정확히 누르지 못해 변경사항이 저장되지 않았을 가능성.

**검증 방법**: portrait_step8_final.png에서 "添加服务器配置" 토스트가 보이므로 일부 저장은 됨. 하지만 최종 Apply 누락 가능.

## 8. 추가 조사 필요 사항

1. **프로필 편집 화면 UI 구조**
   - 어떤 요소를 클릭해야 편집 화면에 진입하는가?
   - 편집 아이콘의 정확한 resource-id와 좌표

2. **NekoBox 설정 파일 구조**
   - JSON 형식? 바이너리?
   - 저장 위치: `/data/data/moe.nb4a/files/` 하위 어디?

3. **프로필 활성화 방법**
   - 생성된 프로필을 어떻게 활성화하는가?
   - 활성화 후 실제 프록시 연결 테스트 방법

## 9. 성공 기준

다음 중 **하나라도** 확인되면 성공:

1. ✅ 프로필 편집 화면에서 Server: 211.254.24.43 확인
2. ✅ 설정 파일에서 "server": "211.254.24.43" 확인
3. ✅ 프로필 활성화 후 `curl --proxy ...`로 211.254.24.43 사용 확인
4. ✅ ADB logcat에서 211.254.24.43:4020 연결 시도 로그 확인

## 10. 현재까지의 결론

**자동화 스크립트**: 작동함 (텍스트 입력, 버튼 클릭 성공)
**프로필 생성**: 확인됨 (토스트 메시지 "添加服务器配置" 표시)
**설정값 적용**: **미검증** (이것이 핵심 문제)

**다음 단계**: 위 검증 프롬프트를 사용하여 실제 설정값 확인 필요
