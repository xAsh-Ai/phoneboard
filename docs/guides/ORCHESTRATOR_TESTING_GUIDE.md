# Google Login Orchestrator - Testing Guide

> **계정 회전 시스템 테스트 가이드**

## 🧪 테스트 레벨

### 1. 단위 테스트 (Unit Tests)

**실행 방법**:
```bash
python test_google_login_retry_orchestrator.py
```

**테스트 항목** (6개):
1. ✅ Account Pool Management (스레드 안전 계정 관리)
2. ✅ LoginWorkflowResult Dataclass (결과 데이터 구조)
3. ✅ Orchestrator Initialization (오케스트레이터 초기화)
4. ✅ Stale Lock Cleanup (5분 타임아웃 잠금 해제)
5. ✅ Quick Workflow Convenience (편의 함수)
6. ✅ Account Rotation Logic (계정 회전 로직)

**예상 출력**:
```
=============================================================
Google Login Retry Orchestrator - Test Suite
=============================================================

Test 1: Account Pool Management (Thread-Safe)
[PASS] Got account 1: test1@gmail.com
[PASS] Got account 2: test2@gmail.com
[PASS] Available accounts: 1
[PASS] Released account 1: True
[PASS] Blacklisted account 2: True
[PASS] Blacklisted accounts: 1
[PASS] Account 2 status: blacklisted
✅ All Account Pool Management tests passed!

...

=============================================================
Test Summary
=============================================================
[PASS] Account Pool Management
[PASS] LoginWorkflowResult
[PASS] Orchestrator Initialization
[PASS] Stale Lock Cleanup
[PASS] Quick Workflow Convenience
[PASS] Account Rotation Logic

Results: 6/6 tests passed
=============================================================
✅ All tests passed! Account rotation system ready.
```

---

### 2. GUI 통합 테스트 (GUI Integration Tests)

**실행 방법**:
```bash
python run_gui.py
```

**테스트 절차**:

#### Step 1: 계정 설정 확인
1. `config/google_accounts.json` 파일 열기
2. 최소 3개의 계정이 있는지 확인:
   ```json
   {
     "accounts": [
       {
         "id": "account_001",
         "email": "account1@gmail.com",
         "password": "password1",
         "status": "available"
       },
       {
         "id": "account_002",
         "email": "account2@gmail.com",
         "password": "password2",
         "status": "available"
       },
       {
         "id": "account_003",
         "email": "account3@gmail.com",
         "password": "password3",
         "status": "available"
       }
     ],
     "settings": {
       "account_rotation_enabled": true,
       "auto_blacklist_on_2fa": true,
       "max_retry_attempts": 3
     }
   }
   ```

#### Step 2: GUI 실행
1. PhoneBoard GUI 실행
2. "YouTube 로그인" 탭 클릭
3. 연결된 디바이스 확인

#### Step 3: 로그인 테스트
1. 테스트할 디바이스 선택
2. "로그인" 버튼 클릭
3. 로그 패널에서 실시간 진행 상황 모니터링

**예상 로그 (성공 시나리오)**:
```
[INFO] 🔄 Google 로그인 시작 (계정 회전 지원)
[INFO] 📧 계정 선택 (시도 1/3): account1@gmail.com
[INFO] 진행중: 로그인 시도 중: account1@gmail.com
[INFO] 진행중: Step 1/5: Navigate to Google
[INFO] 진행중: Step 2/5: Click Sign In
[INFO] 진행중: Step 3/5: Enter Email
[INFO] 진행중: Step 4/5: Enter Password
[INFO] 진행중: Step 5/5: Verify Success
[INFO] 🎥 YouTube 접속 시도
[SUCCESS] ✅ Google 로그인 성공: account1@gmail.com
[INFO]    시도 횟수: 1
```

**예상 로그 (2FA 회전 시나리오)**:
```
[INFO] 🔄 Google 로그인 시작 (계정 회전 지원)
[INFO] 📧 계정 선택 (시도 1/3): account1@gmail.com
[INFO] 진행중: 로그인 시도 중: account1@gmail.com
[WARNING] 🔐 2FA 감지: account1@gmail.com → 블랙리스트 추가
[INFO] 🔄 디바이스 빠른 초기화 시작
[INFO] ✅ 디바이스 초기화 완료
[INFO] 🔧 디바이스 재표준화 시작
[INFO] ✅ 디바이스 재표준화 완료
[INFO] ⏳ 안정화 대기: 5초
[INFO] 📧 계정 선택 (시도 2/3): account2@gmail.com
[INFO] 진행중: 로그인 시도 중: account2@gmail.com
[SUCCESS] ✅ Google 로그인 성공: account2@gmail.com
[INFO]    시도 횟수: 2
[INFO]    시도한 계정: account1@gmail.com, account2@gmail.com
```

#### Step 4: 결과 확인
1. YouTube 로그인 패널에서 디바이스 상태 확인
2. "Status" 컬럼: "success" 표시 확인
3. "Current Step" 컬럼: "✅ 로그인 성공 → YouTube 접속 완료" 확인
4. "Last Login" 컬럼: 타임스탬프 확인

---

### 3. 실제 디바이스 테스트 (Real Device Tests)

**준비사항**:
- ✅ 최소 1개 이상의 Android 디바이스 연결 (`adb devices`)
- ✅ 최소 3개의 Google 계정 (`config/google_accounts.json`)
- ✅ 계정 중 1개는 2FA 활성화 (회전 테스트용)

**테스트 시나리오 1: 정상 로그인 (2FA 없음)**

1. **설정**:
   - 모든 계정의 2FA 비활성화
   - 첫 번째 계정 사용

2. **실행**:
   ```bash
   python run_gui.py
   ```
   - YouTube 로그인 패널
   - 디바이스 선택
   - "로그인" 버튼 클릭

3. **예상 결과**:
   - ✅ 첫 번째 계정으로 로그인 성공
   - ✅ YouTube 앱 실행
   - ✅ 로그인 상태 유지

4. **확인 방법**:
   ```bash
   # 디바이스에서 YouTube 앱 확인
   adb -s <device_id> shell am start -a android.intent.action.VIEW -d https://www.youtube.com

   # UI 덤프로 로그인 상태 확인
   adb -s <device_id> shell uiautomator dump /sdcard/yt_check.xml
   adb -s <device_id> shell cat /sdcard/yt_check.xml | grep -i "sign in"

   # "Sign in" 또는 "로그인" 텍스트가 없으면 성공
   ```

**테스트 시나리오 2: 2FA 감지 → 계정 회전**

1. **설정**:
   - 첫 번째 계정: 2FA 활성화 (SMS 또는 Authenticator)
   - 두 번째 계정: 2FA 비활성화
   - 세 번째 계정: 2FA 비활성화

2. **실행**:
   ```bash
   python run_gui.py
   ```
   - YouTube 로그인 패널
   - 디바이스 선택
   - "로그인" 버튼 클릭

3. **예상 결과**:
   - ⚠️ 첫 번째 계정 2FA 감지
   - 🔒 첫 번째 계정 블랙리스트 추가
   - 🔄 디바이스 빠른 초기화 (~20초)
   - 🔧 디바이스 재표준화
   - ⏳ 안정화 대기 (5초)
   - ✅ 두 번째 계정으로 로그인 성공
   - ✅ YouTube 접속 완료

4. **확인 방법**:
   ```bash
   # 블랙리스트 확인
   python -c "
   from src.youtube.account_manager import AccountManager
   manager = AccountManager()
   blacklisted = manager.get_blacklisted_accounts()
   for acc in blacklisted:
       print(f'❌ {acc[\"email\"]}: {acc[\"reason\"]}')"

   # 예상 출력:
   # ❌ account1@gmail.com: 2FA_SMS_CODE (또는 2FA_AUTHENTICATOR)
   ```

5. **로그 스크린샷**:
   - `screenshots/debug/` 폴더에서 스크린샷 확인
   - 2FA 감지 화면 스크린샷 존재 확인

**테스트 시나리오 3: 모든 계정 2FA → 실패**

1. **설정**:
   - 모든 계정 (3개): 2FA 활성화

2. **실행**:
   ```bash
   python run_gui.py
   ```

3. **예상 결과**:
   - ⚠️ 계정 1 → 2FA 감지 → 블랙리스트
   - ⚠️ 계정 2 → 2FA 감지 → 블랙리스트
   - ⚠️ 계정 3 → 2FA 감지 → 블랙리스트
   - ❌ 로그인 실패: "사용 가능한 계정이 없습니다"

4. **확인 방법**:
   ```python
   from src.youtube.account_manager import AccountManager
   manager = AccountManager()

   # 블랙리스트 확인
   blacklisted = manager.get_blacklisted_accounts()
   print(f"블랙리스트된 계정: {len(blacklisted)}개")  # 예상: 3개

   # 사용 가능한 계정 확인
   available = manager.get_available_accounts_count()
   print(f"사용 가능한 계정: {available}개")  # 예상: 0개
   ```

5. **복구 방법**:
   ```python
   # 블랙리스트 해제 (필요 시)
   manager.unblacklist_account("account1@gmail.com")
   manager.unblacklist_account("account2@gmail.com")
   manager.unblacklist_account("account3@gmail.com")

   # 또는 모든 계정 해제
   for acc in blacklisted:
       manager.unblacklist_account(acc["email"])
   ```

**테스트 시나리오 4: 병렬 실행 (16개 디바이스)**

1. **설정**:
   - 16개 디바이스 연결
   - 최소 16개의 Google 계정

2. **실행**:
   ```bash
   python run_gui.py
   ```
   - 모든 디바이스 선택
   - "일괄 로그인" (또는 각 디바이스마다 "로그인" 클릭)

3. **예상 결과**:
   - ✅ 각 디바이스가 서로 다른 계정 사용 (충돌 없음)
   - ✅ 스레드 안전 잠금 메커니즘 작동
   - ✅ 5분 후 자동 잠금 해제

4. **확인 방법**:
   ```python
   from src.youtube.account_manager import AccountManager
   manager = AccountManager()

   # 사용 중인 계정 확인
   for account in manager.accounts:
       if account.status == "in_use":
           print(f"🔒 {account.email} - locked by {account.locked_by_thread}")
           print(f"   Device: {account.last_used_device}")
   ```

---

## 📊 성공 기준

### 단위 테스트
- ✅ 6/6 테스트 통과
- ✅ 모든 assert 성공
- ✅ 에러 없이 완료

### GUI 통합 테스트
- ✅ 로그 패널에 진행 상황 실시간 표시
- ✅ 디바이스 목록에 상태 업데이트
- ✅ 에러 없이 로그인 완료

### 실제 디바이스 테스트
- ✅ 정상 로그인 성공 (시나리오 1)
- ✅ 2FA 감지 → 계정 회전 → 성공 (시나리오 2)
- ✅ 모든 계정 2FA → 실패 → 블랙리스트 (시나리오 3)
- ✅ 16개 병렬 실행 성공 (시나리오 4)

---

## 🐛 문제 해결

### 문제 1: 테스트 실행 시 UTF-8 에러

**증상**:
```
UnicodeEncodeError: 'cp949' codec can't encode character '\u2705'
```

**해결**:
- 이미 수정됨 (`test_google_login_retry_orchestrator.py`)
- UTF-8 인코딩 래퍼가 파일 상단에 있는지 확인:
  ```python
  import sys
  import io
  sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
  sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
  ```

### 문제 2: Import 에러

**증상**:
```
ModuleNotFoundError: No module named 'src.youtube.google_login_retry_orchestrator'
```

**해결**:
```bash
# 프로젝트 루트에서 실행 확인
cd c:/Users/nhyun/OneDrive/바탕\ 화면/phoneboard

# Python 경로 확인
python -c "import sys; print('\n'.join(sys.path))"

# 모듈 존재 확인
ls src/youtube/google_login_retry_orchestrator.py
```

### 문제 3: ADB 디바이스 연결 안됨

**증상**:
```
List of devices attached
(empty)
```

**해결**:
```bash
# ADB 서버 재시작
adb kill-server
adb start-server

# 디바이스 연결 확인
adb devices

# USB 디버깅 활성화 확인 (디바이스에서)
# 설정 → 개발자 옵션 → USB 디버깅
```

### 문제 4: 2FA 감지 안됨

**증상**:
- 2FA 활성화된 계정인데도 정상 로그인으로 처리됨

**원인**:
- `NaturalGoogleLogin.detect_2fa_challenge()` 메서드가 2FA 화면 인식 실패

**확인**:
```bash
# UI 덤프 확인
adb -s <device_id> shell uiautomator dump /sdcard/login_check.xml
adb -s <device_id> pull /sdcard/login_check.xml

# 2FA 관련 텍스트 찾기
cat login_check.xml | grep -i "verify\|code\|authenticator\|security"
```

**디버깅**:
```python
# 로그인 과정에서 스크린샷 확인
# screenshots/debug/ 폴더의 타임스탬프별 스크린샷 확인
```

### 문제 5: 디바이스 리셋 실패

**증상**:
```
[ERROR] ❌ 디바이스 초기화 오류: ...
```

**확인**:
```python
# YouTubeQuickReset 모듈 확인
from src.recovery.quick_reset_youtube import YouTubeQuickReset

reset_system = YouTubeQuickReset(device_id, logger)
success = reset_system.reset_youtube_data(reboot=False, clear_google_services=True)
print(f"Reset success: {success}")
```

---

## 📝 테스트 체크리스트

### 사전 준비
- [ ] ADB 연결 확인 (`adb devices`)
- [ ] `config/google_accounts.json` 설정 확인
- [ ] 최소 3개의 Google 계정 준비
- [ ] 계정 중 1개는 2FA 활성화 (테스트용)

### 단위 테스트
- [ ] `python test_google_login_retry_orchestrator.py` 실행
- [ ] 6/6 테스트 통과 확인

### GUI 통합 테스트
- [ ] `python run_gui.py` 실행
- [ ] YouTube 로그인 패널 접근
- [ ] 디바이스 선택 및 로그인 버튼 클릭
- [ ] 로그 패널에서 진행 상황 모니터링
- [ ] 성공/실패 결과 확인

### 실제 디바이스 테스트
- [ ] 시나리오 1: 정상 로그인 성공
- [ ] 시나리오 2: 2FA 회전 성공
- [ ] 시나리오 3: 모든 계정 2FA 실패
- [ ] 시나리오 4: 병렬 실행 (가능한 경우)

### 결과 확인
- [ ] 블랙리스트 계정 확인
- [ ] YouTube 로그인 상태 확인
- [ ] 로그 스크린샷 확인
- [ ] 성능 문제 없음 확인

---

**작성일**: 2025-01-04
**버전**: 1.0.0
**작성자**: AI Agent (Claude)
