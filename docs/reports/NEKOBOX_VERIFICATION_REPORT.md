# NekoBox SOCKS5 프로필 검증 보고서

## 실행 일시
2025-10-30

## 검증 목적
디바이스 `988919484344525849`에서 NekoBox 앱의 SOCKS5 프로필이 다음 값으로 정확히 생성되었는지 확인:
- Server: 211.254.24.43
- Port: 4020
- Username: nicegolf
- Password: 1234

## 검증 방법
Desktop Commander MCP를 사용하여 ADB 명령으로 NekoBox 앱을 직접 탐색:
1. 메인 화면에서 프로필 확인
2. 편집 아이콘 클릭하여 설정 화면 진입
3. 각 필드(서버, 포트, 사용자명, 비밀번호)를 개별적으로 클릭
4. UI Automator dump를 통해 EditText의 실제 값 확인

## 검증 결과

### ❌ 프로필 생성 실패

모든 설정값이 기본값으로 유지되었으며, 자동화 스크립트가 입력한 값들이 저장되지 않았습니다.

### 실제 저장된 값

| 필드 | 예상 값 | 실제 값 | 상태 |
|------|---------|---------|------|
| 버전 | SOCKS5 | SOCKS4A | ❌ |
| 서버 | 211.254.24.43 | 127.0.0.1 | ❌ |
| 포트 | 4020 | 1080 | ❌ |
| 사용자명 | nicegolf | (비어있음) | ❌ |
| 비밀번호 | 1234 | (비어있음) | ❌ |

### 증거 자료

#### 1. 메인 화면 ([screenshots/nekobox_main_mcp.png](screenshots/nekobox_main_mcp.png))
- 프로필 표시: "127.0.0.1:1080"
- 프로필 타입: "SOCKS4A"

#### 2. 편집 화면 ([screenshots/edit_screen_mcp.png](screenshots/edit_screen_mcp.png))
- 서버 필드 표시: "127.0.0.1"
- 포트 필드 표시: "1080"
- 사용자명: "未设置" (설정 안됨)

#### 3. 서버 다이얼로그 ([screenshots/server_dialog_mcp.png](screenshots/server_dialog_mcp.png))
```xml
<node text="127.0.0.1" resource-id="android:id/edit" class="android.widget.EditText" />
```
**실제 EditText 값: 127.0.0.1**

#### 4. 포트 다이얼로그 (port_dialog_mcp.xml)
```xml
<node text="1080" resource-id="android:id/edit" class="android.widget.EditText" />
```
**실제 EditText 값: 1080**

## 실패 원인 분석

### 1. 텍스트 입력 방식 문제
자동화 스크립트가 사용한 `adb shell input text` 명령은 기존 텍스트를 **교체하지 않고 추가**합니다.

**예시:**
- 기존값: "127.0.0.1"
- 입력: "211.254.24.43"
- 결과: "127.0.0.1211.254.24.43" (의도하지 않은 결과)

### 2. 텍스트 클리어 실패
스크립트가 시도한 텍스트 삭제 방법들이 모두 작동하지 않음:
- `KEYCODE_DEL` (여러 번 실행)
- `KEYCODE_MOVE_END` + 선택 + 삭제
- 클립보드 방식

### 3. OK 버튼 클릭 누락 가능성
다이얼로그에서 텍스트를 입력한 후 "확定" (확인) 버튼을 정확히 클릭하지 못했을 가능성

### 4. Apply 버튼 클릭 누락
모든 필드 입력 후 최종적으로 "应用" (적용) 버튼을 클릭하지 않아 변경사항이 저장되지 않았을 가능성

## 권장 해결 방법

### 방법 1: 올바른 텍스트 입력 절차 (권장)
```python
# 1. 필드 클릭
tap(server_field_coords)

# 2. EditText 포커스 확인 및 전체 선택
adb_shell("input keyevent KEYCODE_MOVE_HOME")
adb_shell("input keyevent --longpress KEYCODE_SHIFT_LEFT KEYCODE_MOVE_END")

# 3. 새 텍스트 입력 (기존 텍스트 교체됨)
adb_shell("input text '211.254.24.43'")

# 4. OK 버튼 클릭
tap(ok_button_coords)
```

### 방법 2: uiautomator2 라이브러리 활용
```python
import uiautomator2 as u2
d = u2.connect('988919484344525849')

# 서버 필드 찾기 및 값 설정
d(text="服务器").click()
d(resourceId="android:id/edit").set_text("211.254.24.43")
d(text="确定").click()
```

### 방법 3: 수동 검증 후 스크립트 실행
1. 먼저 수동으로 한 필드만 변경하여 저장되는지 테스트
2. 각 단계에서 UI dump로 값 확인
3. 성공적인 수동 절차를 스크립트로 자동화

## 결론

**프로필 생성: 실패**

자동화 스크립트는 NekoBox UI를 성공적으로 탐색했으나, 텍스트 입력 및 저장 단계에서 실패했습니다. 모든 설정값이 기본값(127.0.0.1:1080, SOCKS4A)으로 유지되었으며, 목표했던 211.254.24.43:4020 SOCKS5 프로필은 생성되지 않았습니다.

## 다음 단계

1. 위 권장 방법 중 하나를 선택하여 스크립트 수정
2. 각 필드 입력 후 UI dump로 값 검증
3. 최종 Apply 버튼 클릭 확인
4. 메인 화면으로 돌아가서 프로필 표시 확인
5. 실제 프록시 연결 테스트:
   ```bash
   curl --proxy socks5://nicegolf:1234@211.254.24.43:4020 http://ipinfo.io/ip
   ```

## 참고 파일

### UI Dumps
- `main_ui_mcp.xml` - 메인 화면
- `edit_screen_mcp.xml` - 편집 화면
- `server_dialog_mcp.xml` - 서버 다이얼로그
- `port_dialog_mcp.xml` - 포트 다이얼로그
- `username_dialog_mcp.xml` - 사용자명 다이얼로그
- `after_scroll_mcp.xml` - 스크롤 후 화면

### 스크린샷
- `screenshots/nekobox_main_mcp.png` - 메인 화면
- `screenshots/edit_screen_mcp.png` - 편집 화면
- `screenshots/server_dialog_mcp.png` - 서버 입력 다이얼로그

### 관련 스크립트
- `nekobox_portrait_fixed.py` - 실패한 자동화 스크립트
- `nekobox_interactive_explorer.py` - 검증용 탐색 스크립트
