# Real Device Testing Guide - Google Login Retry Orchestrator

> **실제 디바이스에서 2FA 계정 회전 시스템을 테스트하는 완벽 가이드**

**작성일**: 2025-01-04
**버전**: 1.0.0
**대상**: PhoneBoard 운영자 및 테스트 엔지니어

---

## 📋 테스트 전 준비사항

### 1. 디바이스 준비 (최소 1대, 권장 2-3대)

**필수 조건**:
- ✅ USB 디버깅 활성화
- ✅ ADB 연결 확인: `adb devices`
- ✅ Samsung Internet Browser 설치 (Google 로그인용)
- ✅ USB 케이블 안정적 연결 (데이터 전송 가능한 케이블)

**디바이스 확인**:
```bash
adb devices
# 출력 예시:
# 988919484344525849    device
# 98891a424446354950    device
```

### 2. Google 계정 준비 (최소 3개)

**중요**: 실제 2FA 테스트를 위해 다음 계정 타입이 필요합니다:

#### 계정 타입 A: 2FA 없는 계정 (최소 1개)
- 용도: 정상 로그인 플로우 검증
- 예시: `test_normal@gmail.com`
- 설정: 2단계 인증 **비활성화**

#### 계정 타입 B: 2FA 계정 (최소 2개)
- 용도: 계정 회전 테스트
- 예시: `test_2fa_1@gmail.com`, `test_2fa_2@gmail.com`
- 설정: 2단계 인증 활성화 (SMS, 인증 앱, 이메일 중 하나)

**계정 파일 설정** (`config/google_accounts.json`):
```json
{
  "accounts": [
    {
      "email": "test_normal@gmail.com",
      "password": "password123",
      "status": "available"
    },
    {
      "email": "test_2fa_1@gmail.com",
      "password": "password456",
      "status": "available"
    },
    {
      "email": "test_2fa_2@gmail.com",
      "password": "password789",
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

### 3. 환경 확인

```bash
# Python 의존성
pip install -r requirements.txt

# GUI 실행 테스트
python run_gui.py
# → GUI가 정상 실행되면 Ctrl+C로 종료

# 유닛 테스트 (이미 통과 확인)
python test_google_login_retry_orchestrator.py
# → 6/6 tests passed 확인
```

---

## 🧪 테스트 시나리오

### 시나리오 A: 정상 로그인 (2FA 없음) ⭐ 기본 검증

**목적**: 2FA가 없는 계정으로 정상 로그인이 되는지 확인

**사전 조건**:
- `test_normal@gmail.com` (2FA 비활성화) 계정이 첫 번째에 있어야 함
- 디바이스 1대 준비

**테스트 절차**:

1. **GUI 실행**:
   ```bash
   python run_gui.py
   ```

2. **디바이스 선택**:
   - "디바이스 관리" 탭 클릭
   - 테스트할 디바이스 1개 선택 (체크박스)

3. **YouTube 로그인 패널 이동**:
   - "YouTube 로그인" 탭 클릭

4. **로그인 시작**:
   - "로그인 시작" 버튼 클릭
   - 또는 "선택한 디바이스 로그인" 버튼 클릭

5. **진행 상황 모니터링** (로그 패널):
   ```
   [INFO] 🚀 로그인 워크플로우 시작 (디바이스: 988919484344525849)
   [INFO] 📧 계정 선택 (시도 1/3): test_normal@gmail.com
   [INFO] 진행중: 로그인 시도 중: test_normal@gmail.com
   [INFO] 진행중: 이메일 입력 중...
   [INFO] 진행중: 비밀번호 입력 중...
   [INFO] 🎥 YouTube 접속 시도
   [INFO] ✅ YouTube 접속 및 로그인 상태 확인 완료
   [SUCCESS] ✅ Google 로그인 성공: test_normal@gmail.com
   ```

**예상 결과**:
- ✅ 로그인 성공 (1번 시도만으로 완료)
- ✅ YouTube 자동 접속
- ✅ 로그 패널에 "✅ Google 로그인 성공" 표시
- ✅ 계정 상태: `available` 유지

**실패 시 확인사항**:
- 계정 비밀번호가 올바른지 확인
- 디바이스에서 Samsung Internet Browser가 설치되어 있는지 확인
- 네트워크 연결 상태 확인

---

### 시나리오 B: 2FA 감지 → 계정 회전 ⭐⭐ 핵심 검증

**목적**: 2FA가 감지되면 자동으로 다른 계정으로 전환되는지 확인

**사전 조건**:
- 첫 번째 계정: `test_2fa_1@gmail.com` (2FA 활성화)
- 두 번째 계정: `test_normal@gmail.com` (2FA 비활성화)
- 디바이스 1대 준비

**테스트 절차**:

1. **GUI에서 로그인 시작** (시나리오 A와 동일)

2. **진행 상황 모니터링** (로그 패널):
   ```
   [INFO] 🚀 로그인 워크플로우 시작
   [INFO] 📧 계정 선택 (시도 1/3): test_2fa_1@gmail.com
   [INFO] 진행중: 로그인 시도 중: test_2fa_1@gmail.com
   [INFO] 진행중: 이메일 입력 중...
   [INFO] 진행중: 비밀번호 입력 중...

   ⚠️ [2FA 감지 지점] ⚠️
   [WARNING] 🔐 2FA 감지: test_2fa_1@gmail.com → 블랙리스트 추가
   [INFO] 🔄 디바이스 빠른 초기화 시작
   [INFO] ✅ 디바이스 초기화 완료
   [INFO] 🔧 디바이스 재표준화 시작
   [INFO] ✅ 디바이스 재표준화 완료
   [INFO] ⏳ 안정화 대기: 5초

   ⚡ [계정 회전 지점] ⚡
   [INFO] 📧 계정 선택 (시도 2/3): test_normal@gmail.com
   [INFO] 진행중: 로그인 시도 중: test_normal@gmail.com
   [INFO] 진행중: 이메일 입력 중...
   [INFO] 진행중: 비밀번호 입력 중...
   [INFO] 🎥 YouTube 접속 시도
   [INFO] ✅ YouTube 접속 및 로그인 상태 확인 완료
   [SUCCESS] ✅ Google 로그인 성공: test_normal@gmail.com
   ```

3. **블랙리스트 확인**:
   ```python
   # Python 콘솔에서 확인
   from src.youtube.account_manager import AccountManager
   manager = AccountManager()
   blacklist = manager.get_blacklisted_accounts()
   print(f"블랙리스트: {len(blacklist)}개")
   for acc in blacklist:
       print(f"  - {acc['email']}: {acc['reason']}")
   ```

   출력 예시:
   ```
   블랙리스트: 1개
     - test_2fa_1@gmail.com: 2FA_SMS_CODE
   ```

**예상 결과**:
- ✅ 첫 번째 계정(2FA) 로그인 시도 → 2FA 감지
- ✅ 첫 번째 계정 자동 블랙리스트
- ✅ 디바이스 초기화 (~20초)
- ✅ 디바이스 재표준화
- ✅ **두 번째 계정으로 자동 재시도**
- ✅ 두 번째 계정으로 로그인 성공
- ✅ YouTube 자동 접속

**실패 시 확인사항**:
- 2FA 감지 로직이 제대로 작동하는지 확인 (`natural_google_login.py`)
- 디바이스 초기화가 정상적으로 실행되는지 확인
- 블랙리스트 파일 권한 확인 (`config/google_accounts.json`)

---

### 시나리오 C: 모든 계정 2FA → 실패 처리 ⭐⭐ 엣지 케이스

**목적**: 사용 가능한 모든 계정이 2FA일 때 적절하게 실패 처리되는지 확인

**사전 조건**:
- 3개 계정 모두 2FA 활성화
- 또는 이전 테스트에서 모든 계정이 블랙리스트된 상태

**테스트 절차**:

1. **GUI에서 로그인 시작**

2. **진행 상황 모니터링** (로그 패널):
   ```
   [INFO] 🚀 로그인 워크플로우 시작
   [INFO] 📧 계정 선택 (시도 1/3): test_2fa_1@gmail.com
   [WARNING] 🔐 2FA 감지: test_2fa_1@gmail.com → 블랙리스트 추가
   (디바이스 리셋...)

   [INFO] 📧 계정 선택 (시도 2/3): test_2fa_2@gmail.com
   [WARNING] 🔐 2FA 감지: test_2fa_2@gmail.com → 블랙리스트 추가
   (디바이스 리셋...)

   [INFO] 📧 계정 선택 (시도 3/3): test_2fa_3@gmail.com
   [WARNING] 🔐 2FA 감지: test_2fa_3@gmail.com → 블랙리스트 추가
   (디바이스 리셋...)

   [ERROR] ❌ 모든 시도 실패 (3회) - 시도한 계정: test_2fa_1@gmail.com, test_2fa_2@gmail.com, test_2fa_3@gmail.com
   [ERROR] ❌ Google 로그인 실패: 3회 시도 후 실패
   ```

**예상 결과**:
- ✅ 3개 계정 모두 시도
- ✅ 각 계정마다 2FA 감지 → 블랙리스트
- ✅ 최종적으로 "로그인 실패" 메시지
- ✅ 블랙리스트 3개 계정 확인

**실패 후 복구**:
```python
from src.youtube.account_manager import AccountManager
manager = AccountManager()

# 블랙리스트 해제
manager.unblacklist_account("test_2fa_1@gmail.com")
manager.unblacklist_account("test_2fa_2@gmail.com")
manager.unblacklist_account("test_2fa_3@gmail.com")

# 확인
print(f"사용 가능한 계정: {manager.get_available_accounts_count()}개")
```

---

### 시나리오 D: 병렬 실행 (16 디바이스) ⭐⭐⭐ 스케일 검증

**목적**: 여러 디바이스가 동시에 로그인할 때 스레드 안전성 확인

**사전 조건**:
- 디바이스 2대 이상 (권장: 3-5대)
- 각 디바이스마다 다른 계정 사용 가능

**테스트 절차**:

1. **GUI에서 여러 디바이스 선택**:
   - "디바이스 관리" 탭에서 2-5개 디바이스 체크

2. **"선택한 디바이스 로그인" 버튼 클릭**

3. **로그 패널 모니터링**:
   ```
   [디바이스 988919484344525849]
   [INFO] 📧 계정 선택: test1@gmail.com

   [디바이스 98891a424446354950]
   [INFO] 📧 계정 선택: test2@gmail.com

   [디바이스 988b19394652323039]
   [INFO] 📧 계정 선택: test3@gmail.com
   ```

**예상 결과**:
- ✅ 각 디바이스가 **서로 다른 계정**을 할당받음
- ✅ 동시에 로그인 진행
- ✅ 계정 잠금 충돌 없음 (스레드 안전성)
- ✅ 일부 디바이스에서 2FA 감지 시 독립적으로 계정 회전

**확인사항**:
```python
# 계정 잠금 상태 확인
from src.youtube.account_manager import AccountManager
manager = AccountManager()

for email in ["test1@gmail.com", "test2@gmail.com", "test3@gmail.com"]:
    status = manager.get_account_status(email)
    print(f"{email}: {status['status']} (잠김: {status['is_locked']})")
```

---

## 📊 테스트 결과 기록

### 결과 템플릿

테스트 후 아래 템플릿을 채워서 `docs/reports/` 디렉토리에 저장:

```markdown
# Real Device Test Report - [날짜]

## 환경
- 디바이스 개수: X대
- 계정 개수: Y개
- PhoneBoard 버전: v1.0.0

## 시나리오 A: 정상 로그인
- 결과: ✅ 성공 / ❌ 실패
- 소요 시간: X초
- 비고: ...

## 시나리오 B: 2FA 회전
- 결과: ✅ 성공 / ❌ 실패
- 첫 번째 계정: test_2fa_1@gmail.com (2FA 감지)
- 두 번째 계정: test_normal@gmail.com (로그인 성공)
- 디바이스 리셋 시간: X초
- 전체 소요 시간: Y초
- 비고: ...

## 시나리오 C: 모든 계정 2FA
- 결과: ✅ 성공 / ❌ 실패
- 시도한 계정: 3개
- 블랙리스트된 계정: 3개
- 비고: ...

## 시나리오 D: 병렬 실행
- 결과: ✅ 성공 / ❌ 실패
- 디바이스 개수: X대
- 동시 로그인 성공: Y대
- 계정 충돌 발생: ✅ 있음 / ❌ 없음
- 비고: ...

## 발견된 이슈
1. [이슈 설명]
2. [이슈 설명]

## 개선 제안
1. [제안 내용]
2. [제안 내용]
```

---

## 🔧 문제 해결

### 문제 1: 2FA가 감지되지 않음

**증상**: 2FA 계정인데 정상 로그인 처리됨

**원인**:
- 2FA 감지 로직 버그
- 또는 Google이 이 디바이스/네트워크를 신뢰함

**해결**:
1. 브라우저 쿠키 완전 삭제:
   ```bash
   adb -s <device_id> shell pm clear com.sec.android.app.sbrowser
   ```
2. 다른 네트워크(VPN)로 변경
3. 디바이스 완전 초기화 후 재시도

### 문제 2: 디바이스 리셋이 너무 오래 걸림 (>30초)

**증상**: 리셋 시간이 30초 이상 소요

**원인**:
- ADB 응답 지연
- 디바이스 성능 문제

**해결**:
1. USB 케이블 교체 (고품질 데이터 케이블)
2. ADB 재시작:
   ```bash
   adb kill-server
   adb start-server
   ```
3. 디바이스 재부팅

### 문제 3: 계정이 계속 잠겨있음

**증상**: `is_locked: True` 상태가 계속 유지

**원인**:
- 이전 프로세스가 비정상 종료

**해결**:
```python
from src.youtube.account_manager import AccountManager
manager = AccountManager()

# 5분 대기 (자동 잠금 해제)
# 또는 수동 해제:
manager.release_account("test@gmail.com", success=False)
```

### 문제 4: GUI가 응답하지 않음

**증상**: GUI 버튼 클릭 시 반응 없음

**원인**:
- 메인 스레드 블로킹

**해결**:
1. GUI 강제 종료: Ctrl+C
2. 로그 확인: `logs/app_YYYYMMDD.log`
3. 문제 재현 후 로그 분석

---

## 📈 성공 기준

### 시나리오 A (필수)
- ✅ 2FA 없는 계정으로 로그인 성공
- ✅ YouTube 자동 접속
- ✅ 30초 이내 완료

### 시나리오 B (핵심)
- ✅ 2FA 감지 후 다른 계정으로 회전
- ✅ 두 번째 계정으로 로그인 성공
- ✅ 첫 번째 계정 블랙리스트 확인
- ✅ 전체 90초 이내 완료 (디바이스 리셋 포함)

### 시나리오 C (엣지 케이스)
- ✅ 3회 시도 후 적절한 실패 메시지
- ✅ 3개 계정 모두 블랙리스트 확인
- ✅ GUI가 응답 상태 유지

### 시나리오 D (스케일)
- ✅ 각 디바이스가 다른 계정 할당
- ✅ 계정 잠금 충돌 없음
- ✅ 2-5대 디바이스 동시 로그인 성공
- ✅ 각 디바이스 독립적으로 계정 회전

---

## 📚 관련 문서

- [GOOGLE_LOGIN_RETRY_WORKFLOW_QUICKSTART.md](GOOGLE_LOGIN_RETRY_WORKFLOW_QUICKSTART.md) - 빠른 사용 가이드
- [GOOGLE_LOGIN_ORCHESTRATOR_INTEGRATION.md](GOOGLE_LOGIN_ORCHESTRATOR_INTEGRATION.md) - GUI 통합 가이드
- [ORCHESTRATOR_TESTING_GUIDE.md](ORCHESTRATOR_TESTING_GUIDE.md) - 유닛 테스트 가이드
- [docs/reports/](../reports/) - 이전 테스트 결과 보고서

---

**작성자**: AI Agent (Claude)
**최종 수정**: 2025-01-04
**다음 단계**: 실제 디바이스 테스트 실행 → 결과 보고서 작성
