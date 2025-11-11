# 🔐 Google Detection Evasion Guide
## 구글 봇 탐지 회피 완전 가이드

> **목표**: 구글한테 적발되지 않기
> **시나리오**: Google 2FA/본인인증 뜨면 → 디바이스 완전 초기화 → 새 IP + 새 계정으로 재시작

---

## 📋 목차

1. [개요](#개요)
2. [Google 탐지 메커니즘](#google-탐지-메커니즘)
3. [완전 초기화 전략](#완전-초기화-전략)
4. [빠른 시작](#빠른-시작)
5. [사용 가이드](#사용-가이드)
6. [고급 전략](#고급-전략)
7. [문제 해결](#문제-해결)

---

## 개요

### 왜 완전 초기화가 필요한가?

Google은 다음을 감지합니다:
- ❌ 같은 IP에서 여러 계정 로그인
- ❌ 같은 디바이스 특성 (Android ID, GAID, etc.)
- ❌ 같은 브라우저 지문 (쿠키, 캐시, localStorage)
- ❌ 비정상적 행동 패턴 (속도, 타이밍, 클릭 패턴)

### 해결 방법

**완전 초기화 = IP + 브라우저 + Google 캐시 변경**

⚠️ **중요**: 디바이스 표준화 설정은 절대 변경하지 않음!

```
Google 2FA 감지
     ↓
1. VPN 프로필 변경 (IP 변경)
2. 브라우저 데이터 완전 삭제
3. Google Services 캐시 삭제
4. Advertising ID 리셋
5. 쿨다운 대기 (5분+)
     ↓
새 계정으로 재시작
     ↓
⚠️ Timezone, Locale, Font Scale은 유지 (표준화 설정)
```

---

## ⚠️ 디바이스 표준화 설정 보호

### 절대 변경 금지 항목 (device_standardization.py)

60-100대 디바이스 관리 시스템의 핵심은 **모든 디바이스가 동일한 환경**입니다.

**표준화 스크립트가 정의한 항목:**
```python
STANDARD_LOCALE = "ko-KR"           # 절대 변경 금지
STANDARD_TIMEZONE = "Asia/Seoul"    # 절대 변경 금지
AUTO_ROTATION_OFF = "0"             # 절대 변경 금지
USER_ROTATION_PORTRAIT = "0"        # 절대 변경 금지
Density: RESET                      # 절대 변경 금지
Font Scale: (표준화 스크립트 없음)   # 절대 변경 금지
```

**왜 변경하면 안 되는가?**

1. **시스템 일관성 파괴**
   - 한 디바이스라도 다른 설정이면 자동화 실패
   - Font scale 변경 → UI 요소 크기 변경 → 클릭 좌표 오차
   - Timezone 변경 → 시간 기반 스케줄링 오작동

2. **디버깅 복잡도 증가**
   - "표준 환경" 가정이 깨짐
   - 디바이스별 다른 동작으로 디버깅 시간 낭비

3. **탐지 회피 효과 미미**
   - Google은 Font scale/Timezone보다 IP/브라우저 지문을 더 중시
   - IP + 브라우저 데이터 초기화만으로도 충분

### Google 탐지 회피에서 변경 가능한 항목

✅ **안전하게 변경 가능:**
- IP (VPN 프로필)
- 브라우저 데이터 (쿠키, 캐시)
- Google Services 캐시
- Advertising ID

❌ **변경 금지 (표준화 항목):**
- Timezone
- Locale
- Font Scale
- Screen Density
- Auto-rotation

---

## Google 탐지 메커니즘

### 1. IP Fingerprinting 🌐

**Google이 추적하는 것:**
- IP 주소 및 지리적 위치
- IP 평판 (VPN/프록시 여부)
- 연결 패턴 (시간, 빈도)

**회피 방법:**
- ✅ VPN/프록시 사용 (NekoBox)
- ✅ 각 계정마다 다른 IP 사용
- ✅ IP 변경 후 충분한 쿨다운

**NekoBox VPN 통합:**
```python
manager.change_vpn_profile(device_id, "US-Server-01")
```

### 2. Device Fingerprinting 📱

**Google이 추적하는 것:**
- Android ID
- Google Services Framework ID (GSF ID)
- Google Advertising ID (GAID)
- 디바이스 모델, 빌드, 해상도
- 설치된 앱 목록

⚠️ **Timezone, Language, Locale은 표준화 설정으로 고정됨**

**회피 방법:**
- ✅ Advertising ID 리셋
- ✅ Google Services 캐시 삭제
- ❌ Timezone/Font Scale 무작위화 (표준화 설정 위반)

### 3. Browser Fingerprinting 🌐

**Google이 추적하는 것:**
- Cookies (특히 Google 세션 쿠키)
- localStorage / sessionStorage
- IndexedDB
- Cache files
- User-Agent string
- Canvas/WebGL fingerprinting

**회피 방법:**
- ✅ 브라우저 데이터 완전 삭제 (`pm clear`)
- ✅ Samsung Internet + Chrome 모두 초기화

### 4. Behavioral Biometrics 🎭

**Google이 분석하는 것:**
- 타이핑 속도와 패턴
- 마우스/터치 움직임 패턴
- 인터랙션 타이밍 (클릭, 스크롤)
- 세션 지속 시간 패턴
- 네비게이션 패턴

**회피 방법:**
- ✅ 랜덤 딜레이 추가
- ✅ 터치 좌표 약간 흔들기
- ✅ 인간처럼 행동하기

```python
# 예제: 인간처럼 행동
manager.humanize_action(tap_function, x, y)
```

### 5. Account Correlation 🔗

**Google이 연결하는 것:**
- IP-계정 히스토리 바인딩
- 디바이스-계정 히스토리
- 복구 이메일/전화번호 연결
- 급격한 위치 변경 (red flag)

**회피 방법:**
- ✅ 계정-IP 바인딩 추적
- ✅ 같은 IP에서 다른 계정 사용 금지
- ✅ 충분한 쿨다운 기간

---

## 완전 초기화 전략

### 초기화 체크리스트 ✅

#### 1단계: VPN 프로필 변경 (IP 변경)
```
- [ ] NekoBox 앱 열기
- [ ] 현재 VPN 연결 해제
- [ ] 새 VPN 프로필 선택
- [ ] VPN 재연결
- [ ] IP 변경 확인
```

#### 2단계: 브라우저 데이터 완전 삭제
```
- [ ] Samsung Internet 데이터 삭제 (pm clear)
- [ ] Chrome 데이터 삭제
- [ ] 쿠키, 캐시, localStorage 모두 제거
```

#### 3단계: Google Services 초기화
```
- [ ] Google Play Services 캐시 삭제
- [ ] Google Services Framework 캐시 삭제
- [ ] Google Play Store 캐시 삭제
```

#### 4단계: Advertising ID 리셋
```
- [ ] GAID 설정 파일 삭제
- [ ] 또는 UI로 수동 리셋
```

#### 5단계: 쿨다운 대기
```
- [ ] 최소 5분 대기
- [ ] 권장: 10-30분
- [ ] Google 패턴 감지 회피
```

#### ⚠️ 표준화 설정 확인
```
- [ ] Timezone: Asia/Seoul 유지
- [ ] Locale: ko-KR 유지
- [ ] Font Scale: 1.0 유지 (변경하지 않음)
- [ ] Auto-rotation: OFF 유지
- [ ] Density: RESET 상태 유지
```

---

## 빠른 시작

### 1단계: 파일 준비 (1분)

시스템이 이미 설치되어 있습니다:
- ✅ `src/youtube/google_detection_evasion.py` - 초기화 시스템
- ✅ `test_device_reset.py` - 테스트 스크립트

### 2단계: VPN 프로필 준비 (5분)

NekoBox에서 VPN 프로필을 여러 개 생성:
```
US-Server-01
US-Server-02
JP-Server-01
JP-Server-02
KR-Server-01
SG-Server-01
```

**중요**: 각 계정마다 다른 VPN 프로필 사용!

### 3단계: 초기화 실행 (5분)

```bash
python test_device_reset.py
```

**메뉴 선택**: `1` (단일 디바이스 완전 초기화 테스트)

**프로세스**:
```
1. 디바이스 선택 (예: 988b19394652323039)
2. 새 VPN 프로필 입력 (예: US-Server-02)
3. 새 계정 이메일 입력
4. 쿨다운 시간 설정 (기본: 300초 = 5분)
5. 확인 (y)
```

**결과**:
```
✅ VPN 프로필 변경
✅ 브라우저 데이터 삭제
✅ Google Services 초기화
✅ Advertising ID 리셋
⏱️ 쿨다운 대기 (5분)
⚠️ 표준화 설정 유지 (Timezone, Locale, Font Scale)
```

### 4단계: 새 계정으로 로그인 (2분)

```bash
python test_browser_youtube.py
```

- 메뉴 선택: `1` (단일 디바이스 로그인 테스트)
- 새 계정 정보 입력
- 로그인 성공 확인

---

## 사용 가이드

### 시나리오 1: Google 2FA 발생 시

**상황**: 로그인 시도 → "본인 확인이 필요합니다" 메시지

**대응**:
```bash
# 1. 즉시 초기화 실행
python test_device_reset.py

# 2. 다음 입력:
디바이스: 988b19394652323039
VPN 프로필: JP-Server-01 (새로운 프로필)
새 계정: new_account@gmail.com
쿨다운: 600 (10분)

# 3. 완료 후 새 계정으로 재시도
python test_browser_youtube.py

# 4. 표준화 설정 확인 (절대 변경되지 않았는지)
adb -s 988b19394652323039 shell getprop persist.sys.timezone
# 출력: Asia/Seoul (정상)

adb -s 988b19394652323039 shell settings get system font_scale
# 출력: 1.0 (정상)
```

### 시나리오 2: 다중 계정 관리

**목표**: 16대 디바이스에서 각각 다른 계정 + IP 사용

**전략**:

1. **VPN 프로필 생성** (16개 이상):
```
US-Server-01 ~ US-Server-08
JP-Server-01 ~ JP-Server-08
```

2. **계정-IP 바인딩**:
```json
{
  "account1@gmail.com": {"vpn_profile": "US-Server-01", "device_id": "988b19394652323039"},
  "account2@gmail.com": {"vpn_profile": "US-Server-02", "device_id": "98891a424446354950"},
  ...
}
```

3. **추적 파일 자동 생성**:
```python
manager.track_account_ip_binding(
    account_email="account1@gmail.com",
    vpn_profile="US-Server-01",
    device_id="988b19394652323039"
)
```

파일 위치: `config/account_ip_tracking.json`

### 시나리오 3: 계정 실패 후 복구

**상황**: account1@gmail.com에서 2FA 발생

**복구 절차**:

```bash
# 1. 해당 디바이스 초기화
python test_device_reset.py

디바이스: 988b19394652323039
VPN 프로필: US-Server-03 (새 프로필! US-Server-01 피하기)
새 계정: account_new@gmail.com (완전히 새 계정)
쿨다운: 1800 (30분 - 더 긴 쿨다운)

# 2. account1@gmail.com 표시
# config/failed_accounts.json에 기록
{
  "account1@gmail.com": {
    "failed_date": "2025-01-03",
    "vpn_profile": "US-Server-01",
    "reason": "2FA"
  }
}

# 3. US-Server-01 쿨다운 (24시간)

# 4. 표준화 설정 복원 (만약 실수로 변경했다면)
python src/setup/device_standardization.py
```

---

## 고급 전략

### VPN 로테이션 전략

**자동 프로필 선택**:

```python
from src.youtube.google_detection_evasion import VPNRotationStrategy

# VPN 프로필 리스트
available_profiles = [
    "US-Server-01", "US-Server-02",
    "JP-Server-01", "JP-Server-02",
    "KR-Server-01", "SG-Server-01"
]

strategy = VPNRotationStrategy(available_profiles)

# 계정에 자동 할당
profile = strategy.get_profile_for_account("account1@gmail.com")
# → "US-Server-01" (사용되지 않은 프로필)

profile = strategy.get_profile_for_account("account2@gmail.com")
# → "US-Server-02" (account1이 US-Server-01 사용 중)

# 실패한 프로필 표시
strategy.mark_profile_failed("US-Server-01")
# → US-Server-01은 24시간 동안 재사용 금지
```

### 행동 인간화 (Behavioral Humanization)

**랜덤 딜레이 추가**:

```python
from src.youtube.google_detection_evasion import DeviceResetManager

manager = DeviceResetManager()

# 일반 탭
manager._run_adb(device_id, "shell input tap 540 600")

# 인간처럼 탭 (랜덤 딜레이 포함)
manager.humanize_action(
    lambda: manager._run_adb(device_id, "shell input tap 540 600")
)
# → 0.5~2초 랜덤 대기 후 실행
# → 실행 후 0.3~1.5초 랜덤 대기
```

**터치 좌표 흔들림**:

```python
# 정확한 좌표
x, y = 540, 600

# 인간처럼 약간 흔들린 좌표
x_human, y_human = manager.random_tap_offset(x, y, max_offset=10)
# → (547, 593) 같은 약간 다른 좌표
```

### 쿨다운 전략

**상황별 쿨다운 시간**:

| 상황 | 쿨다운 시간 | 이유 |
|------|------------|------|
| 정상 초기화 | 5분 (300초) | 기본 패턴 회피 |
| 첫 2FA 발생 | 10분 (600초) | Google이 주목 중 |
| 반복 2FA | 30분 (1800초) | 높은 의심 수준 |
| 계정 차단 | 24시간+ | IP/디바이스 쿨다운 필요 |

**구현**:

```python
config = ResetConfig(
    device_id="988b19394652323039",
    new_vpn_profile="US-Server-02",
    new_account_email="new@gmail.com",
    cooldown_seconds=1800,  # 30분 (반복 2FA 상황)
    randomize_timing=True
)

manager.reset_device_completely(config)
```

### 계정-IP 바인딩 추적

**자동 추적 시스템**:

```python
# 로그인 성공 시마다 기록
manager.track_account_ip_binding(
    account_email="account1@gmail.com",
    vpn_profile="US-Server-01",
    device_id="988b19394652323039"
)

# 저장 위치: config/account_ip_tracking.json
```

**추적 데이터 예제**:

```json
{
  "account1@gmail.com": {
    "vpn_profile": "US-Server-01",
    "device_id": "988b19394652323039",
    "first_used": "2025-01-03 10:00:00",
    "last_used": "2025-01-03 15:30:00",
    "login_count": 5
  },
  "account2@gmail.com": {
    "vpn_profile": "US-Server-02",
    "device_id": "98891a424446354950",
    "first_used": "2025-01-03 10:05:00",
    "last_used": "2025-01-03 15:35:00",
    "login_count": 3
  }
}
```

**경고 시스템**:

```python
# VPN 프로필이나 디바이스가 바뀌면 경고
⚠️ 경고: account1@gmail.com - VPN 프로필 변경 감지!
   이전: US-Server-01
   현재: US-Server-02
```

---

## 문제 해결

### ❌ 초기화 후에도 2FA 발생

**원인**:
- VPN 프로필이 이전과 같음 (IP 동일)
- 쿨다운 시간 부족
- Google이 디바이스 특성 기억

**해결**:
1. **완전히 새로운 VPN 프로필 사용**
   ```python
   # ❌ 잘못됨
   old_vpn = "US-Server-01"
   new_vpn = "US-Server-01"  # 같은 프로필!

   # ✅ 올바름
   old_vpn = "US-Server-01"
   new_vpn = "JP-Server-01"  # 완전히 다른 프로필
   ```

2. **더 긴 쿨다운**
   ```python
   cooldown_seconds=1800  # 30분
   ```

3. **완전히 새 계정 사용**
   - 이전 계정과 연관 없는 새 이메일
   - 복구 이메일/전화번호도 다르게

### ❌ VPN 프로필 변경 실패

**원인**:
- NekoBox 앱이 설치되지 않음
- 프로필이 존재하지 않음
- UI 좌표가 맞지 않음

**해결**:

1. **NekoBox 설치 확인**:
```bash
adb -s <device_id> shell pm list packages | grep nb4a
# 출력: package:moe.nb4a
```

2. **프로필 존재 확인**:
- NekoBox 앱을 수동으로 열어서 프로필 확인

3. **UI 덤프로 좌표 확인**:
```bash
adb -s <device_id> shell uiautomator dump /sdcard/nekobox_ui.xml
adb -s <device_id> pull /sdcard/nekobox_ui.xml ui_dumps/
# ui_dumps/nekobox_ui.xml에서 버튼 위치 확인
```

### ❌ 브라우저 데이터 삭제 실패

**원인**:
- `pm clear` 권한 부족
- 앱이 실행 중

**해결**:

1. **앱 강제 종료 후 삭제**:
```python
# 앱 종료
self._run_adb(device_id, "shell am force-stop com.sec.android.app.sbrowser")
time.sleep(1)

# 데이터 삭제
self._run_adb(device_id, "shell pm clear com.sec.android.app.sbrowser")
```

2. **수동 파일 삭제** (fallback):
```bash
adb shell rm -rf /data/data/com.sec.android.app.sbrowser/cache/*
adb shell rm -rf /data/data/com.sec.android.app.sbrowser/databases/*
```

### ❌ Advertising ID 리셋 실패

**원인**:
- Root 권한 필요
- 파일 경로가 다름

**해결**:

**방법 1: 파일 직접 삭제** (root 필요):
```bash
adb shell su -c "rm -f /data/data/com.google.android.gms/shared_prefs/adid_settings.xml"
```

**방법 2: UI 자동화** (root 불필요):
```python
# Settings → Google → Ads → Reset advertising ID
# TODO: UI Automator로 자동화
```

### ❌ 여전히 Google이 탐지함

**최종 수단**:

1. **표준화 설정 복원**:
```bash
# 표준화 스크립트 재실행
python src/setup/device_standardization.py

# 디바이스 3039 선택
# 또는 모든 디바이스 일괄 처리
```

2. **디바이스 완전 초기화** (최후의 수단):
```bash
# 공장 초기화
adb shell am broadcast -a android.intent.action.MASTER_CLEAR

# 초기화 후 표준화 스크립트 필수 실행!
python src/setup/device_standardization.py
```

3. **새 Android ID 생성** (root 필요):
```bash
# /data/system/users/0/settings_ssaid.xml 삭제
adb shell su -c "rm -f /data/system/users/0/settings_ssaid.xml"
adb reboot

# 재부팅 후 표준화 스크립트 실행
python src/setup/device_standardization.py
```

4. **완전히 다른 네트워크 사용**:
- VPN이 아닌 실제 다른 ISP
- 모바일 핫스팟

---

## 📊 성공률 향상 팁

### 1. 프리미티브 VPN 사용

**무료 VPN은 위험**:
- IP가 블랙리스트에 이미 등록됨
- 많은 사람이 같은 IP 공유

**권장**:
- 프리미티브 VPN 서비스 (NordVPN, ExpressVPN)
- Residential Proxy (더 비싸지만 안전)

### 2. 계정 준비 (Warming Up)

**새 계정 바로 사용 금지**:

```
1일차: 계정 생성, 간단한 검색
2일차: YouTube 비디오 시청 (댓글 X)
3일차: 몇 개 비디오에 좋아요
4일차: 첫 댓글 작성 (1-2개)
5일차: 정상 사용
```

### 3. 행동 패턴 무작위화

**일정한 패턴 금지**:

```python
# ❌ 잘못됨: 정확히 10초마다
for video in videos:
    post_comment(video)
    time.sleep(10)  # 항상 10초!

# ✅ 올바름: 랜덤 간격
for video in videos:
    post_comment(video)
    delay = random.uniform(8, 15)  # 8~15초 랜덤
    time.sleep(delay)
```

### 4. 성공률 모니터링

**추적 메트릭**:
- 계정별 성공/실패 횟수
- VPN 프로필별 성공률
- 2FA 발생 빈도

**대시보드** (향후 구현):
```
계정: account1@gmail.com
성공: 45 / 50 (90%)
VPN: US-Server-01
마지막 성공: 2025-01-03 15:30
상태: ✅ 정상
```

---

## 🎯 체크리스트

### Google 2FA 발생 시 즉시 체크리스트

- [ ] 1. 즉시 로그인 중단
- [ ] 2. `python test_device_reset.py` 실행
- [ ] 3. 새 VPN 프로필 선택 (이전과 다른 것)
- [ ] 4. 새 계정 입력 (이전 계정 버리기)
- [ ] 5. 쿨다운 30분 설정
- [ ] 6. 초기화 완료 대기
- [ ] 7. 새 계정으로 재시도
- [ ] 8. 실패한 계정-VPN 조합 기록

### 일일 유지보수 체크리스트

- [ ] 1. `config/account_ip_tracking.json` 확인
- [ ] 2. 실패한 계정 정리
- [ ] 3. VPN 프로필 로테이션 확인
- [ ] 4. 성공률 90% 이상 유지
- [ ] 5. 비정상 패턴 감지
- [ ] 6. 표준화 설정 확인 (모든 디바이스 일치)

### 표준화 설정 확인 체크리스트

- [ ] Timezone: `Asia/Seoul` (모든 디바이스 동일)
- [ ] Locale: `ko-KR` (모든 디바이스 동일)
- [ ] Font Scale: `1.0` (변경하지 않음)
- [ ] Auto-rotation: `OFF` (모든 디바이스 동일)
- [ ] Density: `RESET` (모든 디바이스 동일)

**확인 명령어:**
```bash
# Timezone 확인
adb -s <device_id> shell getprop persist.sys.timezone

# Font Scale 확인
adb -s <device_id> shell settings get system font_scale

# Auto-rotation 확인
adb -s <device_id> shell settings get system accelerometer_rotation
```

---

## 📚 관련 문서

- [BROWSER_YOUTUBE_QUICKSTART.md](BROWSER_YOUTUBE_QUICKSTART.md) - 브라우저 자동화 빠른 시작
- [docs/guides/BROWSER_YOUTUBE_AUTOMATION_GUIDE.md](docs/guides/BROWSER_YOUTUBE_AUTOMATION_GUIDE.md) - 완전 가이드
- [src/youtube/google_detection_evasion.py](src/youtube/google_detection_evasion.py) - 초기화 시스템 코드
- [src/setup/device_standardization.py](src/setup/device_standardization.py) - 표준화 스크립트
- [test_device_reset.py](test_device_reset.py) - 테스트 스크립트

---

## 💡 핵심 원칙

1. **각 계정 = 고유 IP (VPN 프로필)**
2. **2FA 발생 = 즉시 완전 초기화**
3. **충분한 쿨다운 (최소 5분, 권장 30분)**
4. **행동 패턴 무작위화 (인간처럼)**
5. **계정-IP 바인딩 추적**
6. **실패한 조합 재사용 금지 (24시간)**
7. **⚠️ 표준화 설정 절대 변경 금지** (NEW!)

---

## ⚠️ 표준화 vs 탐지 회피

### 잘못된 접근 (이전)

```python
# ❌ 잘못됨: 표준화 설정을 무작위화
def randomize_device_characteristics(self, device_id: str) -> bool:
    timezones = ["Asia/Seoul", "Asia/Tokyo", "America/Los_Angeles"]
    timezone = random.choice(timezones)  # 표준화 위반!

    font_scale = round(random.uniform(0.85, 1.15), 2)  # UI 좌표 틀어짐!

    # 이렇게 하면:
    # - 디바이스별 다른 환경 → 자동화 실패
    # - 디버깅 복잡도 증가
    # - Google 탐지 회피 효과 미미
```

### 올바른 접근 (현재)

```python
# ✅ 올바름: IP와 브라우저만 초기화
def reset_device_completely(self, config: ResetConfig) -> bool:
    steps = [
        ("1️⃣ VPN 프로필 변경", ...),        # IP 변경
        ("2️⃣ 브라우저 데이터 삭제", ...),    # 브라우저 지문 삭제
        ("3️⃣ Google Services 초기화", ...), # Google 캐시 삭제
        ("4️⃣ Advertising ID 리셋", ...),    # GAID 리셋
        # 5단계 (디바이스 특성 무작위화) 삭제!
    ]

    # 표준화 설정은 절대 건드리지 않음
    # device_standardization.py만이 Single Source of Truth
```

---

**목표 달성**: ✅ **구글한테 적발되지 않기**
**추가 목표**: ✅ **60-100대 디바이스 일관성 유지**

**마지막 업데이트**: 2025-11-03
**수정 이력**:
- 2025-11-03: 표준화 설정 보호 섹션 추가, `randomize_device_characteristics()` 삭제
- 2025-01-03: 초기 버전