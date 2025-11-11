# Laixi API를 사용한 Google 로그인 자동화 가이드

## 개요

Google 로그인 자동화에서 계속 막혔던 문제를 **Laixi API를 사용하여 우회**하는 방법을 소개합니다.

### 문제점
- **ADB + UI Automator**: Google의 봇 감지 회피 어려움
- **Appium**: 자동화 탐지율 100%
- **Playwright/CDP**: Android에서 불안정

### 해결책
- **Laixi API**: 자체 자동화 엔진 사용 → 봇 탐지 회피 가능성 높음
- **하이브리드 접근**: Laixi + ADB 조합 → 안정성 + 자동화 회피

---

## 준비물

### 1. Laixi 설치 및 설정

```bash
# Laixi 앱이 각 디바이스에 설치되어 있어야 함
# Windows: Laixi App (http://laixi.io/)
# Android: Laixi App 설치 (Google Play 또는 APK)
```

### 2. Laixi API 확인

```python
from src.laixi.laixi_api_client import LaixiAPIClient

# API 가용성 확인
client = LaixiAPIClient()
if client.is_available():
    print("✓ Laixi API 사용 가능")
    devices = client.list_devices()
    print(f"발견된 디바이스: {len(devices)}개")
else:
    print("✗ Laixi API를 사용할 수 없음")
```

### 3. 테스트 스크립트 설정

두 가지 테스트 스크립트가 제공됩니다:

#### A. Pure Laixi 버전 (test_laixi_google_login.py)
- Laixi API만 사용
- 더 깔끔하지만 기능 제한 가능
- 테스트 목적

#### B. 하이브리드 버전 (test_laixi_hybrid_login.py) **권장**
- Laixi + ADB 조합
- 더 안정적이고 강력함
- 프로덕션 사용 권장

---

## 빠른 시작 (하이브리드 버전)

### 1단계: 설정 파일 수정

`test_laixi_hybrid_login.py` 파일에서 다음을 수정:

```python
config = TestConfig(
    device_id="98891a424446354950",        # ← ADB 디바이스 ID (adb devices 에서 확인)
    laixi_device_name="Device-1",          # ← Laixi 앱에서 설정한 이름
    google_email="your_email@gmail.com",   # ← Google 계정 이메일
    google_password="your_password",       # ← Google 계정 비밀번호
    use_laixi_primary=True,                # ← True: Laixi 우선, False: ADB 우선
    enable_hybrid=True
)
```

### 2단계: ADB 디바이스 ID 확인

```bash
# 터미널에서 실행
adb devices

# 출력 예:
# List of attached devices
# 98891a424446354950    device
# ↑ 이 ID를 device_id에 입력
```

### 3단계: Laixi 디바이스 이름 확인

1. Laixi 앱 열기
2. 디바이스 목록에서 디바이스 이름 확인
3. 또는 다음 코드로 확인:

```python
from src.laixi.laixi_api_client import LaixiAPIClient

client = LaixiAPIClient()
devices = client.list_devices()
for device in devices:
    print(f"이름: {device['name']}, ID: {device['id']}")
```

### 4단계: 테스트 실행

```bash
# PowerShell에서 실행
python test_laixi_hybrid_login.py

# 또는
python -m asyncio test_laixi_hybrid_login.py
```

### 5단계: 결과 확인

테스트 완료 후:

1. **스크린샷**: `screenshots/hybrid_login/` 폴더에 저장
   - `01_initial_state.png`
   - `02_google_login_page.png`
   - `03_email_entered.png`
   - 등등...

2. **결과 JSON**: `test_results/laixi_hybrid_login_results.json`
   ```json
   {
     "device_id": "98891a424446354950",
     "laixi_device": "Device-1",
     "success": true,
     "steps": [...],
     "total_duration": 45.32
   }
   ```

---

## 하이브리드 전략

### Laixi 우선 모드 (`use_laixi_primary=True`)

```
Laixi 시도 → 성공: 완료
          → 실패: ADB로 폴백
```

**장점:**
- Laixi의 자연스러운 자동화 → 봇 탐지 회피
- 실패 시 ADB로 복구

**사용 시나리오:**
- 첫 시도 또는 안정성이 중요할 때
- Laixi API가 안정적인 환경

### ADB 우선 모드 (`use_laixi_primary=False`)

```
ADB 시도 → 성공: 완료
       → 실패: Laixi로 폴백
```

**장점:**
- ADB의 빠르고 신뢰할 수 있는 작업
- 실패 시 Laixi로 우회

**사용 시나리오:**
- Laixi가 불안정할 때
- 속도가 중요할 때

---

## 주요 기능

### 1. 자동 재시도

텍스트 입력에서:
```python
# ADB로 먼저 시도
pwd_ok = self.adb_input_text(password)

# ADB 실패 시 자동으로 Laixi 사용
if not pwd_ok and self.laixi_device_id:
    pwd_ok = self.laixi_input_text(password)
```

### 2. 스크린샷 기록

각 주요 단계마다 스크린샷 저장:
- Google 로그인 페이지
- 이메일 입력 후
- 비밀번호 입력 후
- YouTube 접속 후

### 3. 상세한 로깅

```
✓ [adb_connect] ADB 연결 성공: 98891a424446354950 (0.45s)
✓ [laixi_connect] Laixi 연결 성공 (1.23s)
✓ [screenshot] 저장: screenshots/hybrid_login/01_initial_state.png (0.78s)
✓ [open_google_login] Google 로그인 페이지 열기 시도 (3.45s)
✓ [enter_email] 이메일 입력 완료 (2.12s)
```

---

## 문제 해결

### Q1: "Laixi API를 사용할 수 없음"

**원인:**
- Laixi 앱이 실행 중이 아님
- Laixi API 서버가 응답하지 않음

**해결:**
```bash
# 1. Laixi 앱 재실행
# 2. Windows 방화벽 확인 (Laixi port 허용)
# 3. 또는 ADB 우선 모드 사용
config.use_laixi_primary = False
```

### Q2: "텍스트 입력이 안 됨"

**원인:**
- ADB와 Laixi 모두 실패
- 입력 필드 포커스 없음

**해결:**
```python
# 입력 전 탭으로 포커스 확보
self.adb_tap(540, 840, "입력 필드")
time.sleep(0.5)  # 포커스 대기
self.adb_input_text(text)
```

### Q3: 스크린샷이 너무 많음

**조정:**
```python
# 특정 스크린샷만 활성화
# adb_screenshot() 호출 제거 또는 주석

# 또는 필요한 것만 선택
self.adb_screenshot("important_step.png")  # ← 이것만 실행
```

---

## 다음 단계

### 1단계: Pure Laixi 테스트 (선택)
```bash
python test_laixi_google_login.py
```
- Laixi API만 사용하는 경우 어떻게 되는지 확인

### 2단계: 하이브리드 테스트 (권장)
```bash
python test_laixi_hybrid_login.py
```
- Laixi + ADB 조합이 얼마나 잘 작동하는지 확인

### 3단계: 실제 자동화 통합
성공하면 다음 파일에 통합:
- `src/youtube/google_login_hybrid.py` 개선
- `src/youtube/google_login_retry_orchestrator.py` 업데이트

### 4단계: 배포 및 테스트
```bash
# 여러 디바이스에서 테스트
for device in device_list:
    python test_laixi_hybrid_login.py --device $device
```

---

## 기술 상세

### Laixi API 메서드

```python
client = LaixiAPIClient()

# 디바이스 정보
client.list_devices()                      # 연결된 디바이스 목록
client.get_device_info(device_id)          # 특정 디바이스 정보

# 스크린샷
client.get_screenshot(device_id, filename) # 스크린샷 저장

# 텍스트 입력
client.input_text(device_id, text)         # 텍스트 입력
client.send_clipboard(device_id, text)     # 클립보드 설정

# 클립보드 읽기
client.get_clipboard(device_id)            # 클립보드 내용 읽기
```

### ADB 명령 통합

```python
# ADB로 기본 작업
adb_command(f'shell input tap {x} {y}')           # 탭
adb_command(f'shell input text "{text}"')        # 텍스트 입력
adb_command(f'shell screencap /sdcard/{file}')   # 스크린샷
adb_command(f'shell am start -a android.intent.action.VIEW -d "{url}" com.android.chrome')  # 브라우저 열기
```

---

## 성공 체크리스트

테스트 실행 전에 다음을 확인하세요:

- [ ] ADB 디바이스 ID 확인됨 (`adb devices`)
- [ ] Laixi 앱 설치되고 실행 중
- [ ] Laixi 디바이스 이름 확인됨
- [ ] Google 계정 이메일/비밀번호 준비됨
- [ ] `test_laixi_hybrid_login.py` 설정 수정됨
- [ ] Python 3.8 이상 설치됨
- [ ] 필요한 라이브러리 설치됨 (`pip install -r requirements.txt`)

---

## 예상 결과

### 성공한 경우
```
====================================================
Laixi + ADB 하이브리드 Google 로그인 테스트
전략: laixi_primary_hybrid
====================================================
✓ [adb_connect] ADB 연결 성공 (0.45s)
✓ [laixi_connect] Laixi 연결 성공 (1.23s)
✓ [open_google_login] Google 로그인 페이지 열기 (4.12s)
✓ [enter_email] 이메일 입력 완료 (2.45s)
✓ [enter_password] 비밀번호 입력 완료 (2.34s)
✓ [verify_login] 로그인 검증 완료 (2.12s)
✓ [verify_youtube] YouTube 접속 완료 (5.23s)

====================================================
✓ 테스트 성공!
====================================================

총 소요 시간: 19.94초
```

### 실패한 경우
```
✗ [enter_email] 이메일 입력 실패
결과: test_results/laixi_hybrid_login_results.json에서 상세 오류 확인
```

---

## 참고 자료

- Laixi API 문서: `src/laixi/laixi_api_client.py`
- 기존 Google 로그인 구현: `src/youtube/google_login_hybrid.py`
- ADB 명령 레퍼런스: `src/device/phoneboard_manager.py`

---

## 피드백

테스트 결과를 저장하고 분석하세요:

```bash
# 결과 조회
cat test_results/laixi_hybrid_login_results.json

# 스크린샷 확인
ls screenshots/hybrid_login/

# 로그 분석
grep -E "✓|✗" test_laixi_hybrid_login.py
```

성공하면 `src/youtube/` 폴더의 Google 로그인 자동화를 이 방식으로 업그레이드할 준비가 완료됩니다!
