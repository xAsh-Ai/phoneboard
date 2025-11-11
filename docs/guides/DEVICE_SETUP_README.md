# PhoneBoard 디바이스 자동 설정 시스템

Galaxy S8 디바이스를 공장초기화 후 **NekoBox VPN + YouTube**까지 완전 자동으로 설정하는 시스템

---

## 📋 목차

1. [개요](#개요)
2. [전제조건](#전제조건)
3. [설치 방법](#설치-방법)
4. [Phase 1: 단일 기기 설정](#phase-1-단일-기기-설정)
5. [Phase 2: 전체 기기 일괄 설정](#phase-2-전체-기기-일괄-설정)
6. [설정 파일](#설정-파일)
7. [문제 해결](#문제-해결)

---

## 개요

### 자동화 범위

**✅ 자동화 가능:**
- 디바이스 기본 초기화 (화면 켜기, 잠금 해제)
- WiFi 자동 연결
- NekoBox APK 다운로드 및 설치
- NekoBox 프록시 프로필 자동 구성 (UI Automator)
- NekoBox VPN 자동 활성화
- YouTube APK 다운로드 및 설치
- YouTube 초기 설정 (권한 허용, 로그인 스킵)

**❌ 수동 필수:**
- 공장초기화 후 초기 설정 마법사 (언어, Google 계정 등)
- USB 디버깅 활성화 (보안상 자동화 불가)
- ADB 연결 승인

### 소요 시간

| 작업 | 1대 | 16대 (순차) | 16대 (병렬) |
|------|-----|------------|------------|
| 수동 작업 | 3-5분 | 48-80분 | 48-80분 |
| 자동 설정 | 3-5분 | 48-80분 | **3-5분** |

---

## 전제조건

### 1. 공장초기화 후 수동 작업 (1회)

각 디바이스에서 다음 작업을 **반드시 수동으로** 완료해야 합니다:

#### Step 1: 초기 설정 마법사 완료
```
1. 언어 선택
2. WiFi 연결 (선택 사항)
3. Google 계정 설정 → 건너뛰기 권장
4. 날짜/시간 설정
```

#### Step 2: USB 디버깅 활성화
```
설정 → 휴대전화 정보 → 빌드 번호 7회 탭
설정 → 개발자 옵션 → USB 디버깅 활성화
설정 → 개발자 옵션 → USB 디버깅(보안 설정) 활성화 (선택)
```

#### Step 3: ADB 연결 승인
```
PC와 USB 연결 시 나타나는 다이얼로그:
"USB 디버깅 허용" → "항상 허용" 체크 → "확인"
```

### 2. 소프트웨어 요구사항

- Python 3.8+
- ADB (Android Debug Bridge)
- 기존 PhoneBoard 의존성:
  ```bash
  pip install -r requirements.txt
  ```

---

## 설치 방법

### 1. 파일 확인

다음 파일들이 있는지 확인:

```
phoneboard/
├── single_device_setup.py          # Phase 1: 단일 기기 설정
├── batch_device_setup.py           # Phase 2: 전체 일괄 설정
├── test_single_device_setup.py     # Phase 1 테스트
├── test_batch_device_setup.py      # Phase 2 테스트
├── config/
│   ├── single_device_config.json   # 단일 기기 설정
│   └── batch_device_config.json    # 전체 기기 설정
```

### 2. 설정 파일 수정

프록시 정보를 실제 환경에 맞게 수정:

```bash
# 단일 기기 설정
vim config/single_device_config.json

# 전체 기기 설정
vim config/batch_device_config.json
```

---

## Phase 1: 단일 기기 설정

### 1단계: Dry-run 테스트 (사전 검증)

```bash
python test_single_device_setup.py --device DEVICE_ID --dry-run
```

**확인 사항:**
- ✅ ADB 연결 성공
- ✅ USB 디버깅 활성화 확인
- ✅ 디바이스 정보 조회 가능

### 2단계: 단일 기기 전체 설정

```bash
python single_device_setup.py --device DEVICE_ID
```

또는 테스트 스크립트 사용:

```bash
python test_single_device_setup.py --device DEVICE_ID
```

### 3단계: 검증

설정 완료 후 다음 사항 확인:

```bash
# NekoBox 설치 확인
adb -s DEVICE_ID shell pm list packages moe.nb4a

# YouTube 설치 확인
adb -s DEVICE_ID shell pm list packages com.google.android.youtube

# VPN 연결 확인
adb -s DEVICE_ID shell ifconfig | grep tun0
```

### 4단계: 다중 안정성 테스트 (선택)

```bash
# 3회 연속 테스트
python test_single_device_setup.py --device DEVICE_ID --multiple 3
```

**성공 기준:**
- 3회 모두 성공
- 평균 소요 시간 5분 이내
- 모든 단계 완료

---

## Phase 2: 전체 기기 일괄 설정

### ⚠️ 주의사항

Phase 2는 **Phase 1이 완전히 검증된 후에만** 진행하세요!

### 1단계: 사전 검증

모든 디바이스 연결 상태 확인:

```bash
python test_batch_device_setup.py --pre-check
```

**확인 사항:**
- ✅ 모든 디바이스 ADB 연결
- ✅ USB 디버깅 활성화
- ✅ 디바이스 정보 조회 가능

### 2단계: 소규모 테스트 (2-3대)

```bash
# 처음 3대로 먼저 테스트
python test_batch_device_setup.py --small-batch 3
```

**성공 시**: 전체 적용 진행
**실패 시**: 실패 원인 해결 후 재시도

### 3단계: 전체 디바이스 일괄 설정

#### 병렬 실행 (권장, 빠름)

```bash
python batch_device_setup.py --parallel
```

#### 순차 실행 (안정성 우선)

```bash
python batch_device_setup.py --sequential
```

#### 특정 디바이스만 설정

```bash
python batch_device_setup.py --devices DEVICE_1 DEVICE_2 DEVICE_3
```

### 4단계: 결과 확인

설정 완료 후 통계 확인:

```
[통계]
  • 전체 디바이스: 16대
  • 성공: 16대 (100.0%)
  • 실패: 0대 (0.0%)
  • 총 소요 시간: 245.32초 (4.1분)
  • 평균 소요 시간 (성공): 242.15초 (4.0분)
```

---

## 설정 파일

### single_device_config.json

```json
{
  "test_device_id": "98895a463343344756",
  "proxy_profile": {
    "name": "PhoneBoard_Test_Proxy",
    "proxy_type": "socks",
    "server": "211.254.26.175",
    "port": 5075,
    "username": "nicegolf",
    "password": "1234"
  },
  "wifi_settings": {
    "preferred_ssids": ["AndroidAP", "WiFi", "Guest"],
    "connection_timeout": 30
  },
  "timeouts": {
    "nekobox_install": 60,
    "nekobox_vpn_connect": 30,
    "youtube_install": 90
  },
  "retry": {
    "max_attempts": 3,
    "backoff_seconds": 5
  }
}
```

### batch_device_config.json

```json
{
  "proxy_profiles": [
    {
      "name": "Proxy_1",
      "proxy_type": "socks",
      "server": "211.254.26.175",
      "port": 5075,
      "username": "nicegolf",
      "password": "1234"
    },
    {
      "name": "Proxy_2",
      "proxy_type": "socks",
      "server": "211.254.24.120",
      "port": 4020,
      "username": "nicegolf",
      "password": "1234"
    }
  ],
  "execution_mode": "parallel",
  "max_parallel_workers": 16,
  "retry": {
    "retry_failed_devices": true,
    "max_retry_attempts": 2
  }
}
```

---

## 문제 해결

### ADB 연결 실패

**증상:**
```
[ERROR] ADB 연결 실패 또는 디바이스가 준비되지 않음
```

**해결:**
```bash
# ADB 서버 재시작
adb kill-server
adb start-server

# 디바이스 목록 확인
adb devices

# 특정 디바이스 연결 확인
adb -s DEVICE_ID get-state
```

### WiFi 연결 실패

**증상:**
```
[ERROR] WiFi 연결 실패
```

**해결:**
1. 개방형 WiFi가 있는지 확인
2. WiFi SSID를 설정 파일에 추가
3. 수동으로 WiFi 연결 후 진행

### NekoBox 설치 실패

**증상:**
```
[ERROR] NekoBox APK 설치 실패
```

**해결:**
```bash
# APK 다운로드 확인
ls -lh apks/NekoBox-*.apk

# 수동 설치 시도
adb -s DEVICE_ID install -r apks/NekoBox-1.4.0-arm64-v8a.apk

# "알 수 없는 출처 허용" 설정 (Android 9+는 자동)
adb -s DEVICE_ID shell settings put global install_non_market_apps 1
```

### NekoBox 프로필 구성 실패

**증상:**
```
[ERROR] NekoBox 프로필 구성 실패
```

**해결:**
1. NekoBox 버전 확인 (UI 변경 가능성)
2. 수동으로 프로필 1개 구성 후 스크린샷 확인
3. UI 요소 변경 시 `nekobox_profile_manager.py` 업데이트

### VPN 연결 실패

**증상:**
```
[ERROR] NekoBox VPN 활성화 실패
```

**해결:**
```bash
# VPN 권한 확인
adb -s DEVICE_ID shell dumpsys connectivity | grep VPN

# 수동으로 VPN 활성화 시도
adb -s DEVICE_ID shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity

# 프록시 서버 연결 가능 여부 확인
ping 211.254.26.175
```

### YouTube 설치 실패

**증상:**
```
[ERROR] YouTube 설치 실패
```

**해결:**
1. VPN 연결 상태 확인
2. 대체 APK 소스 사용
3. 수동으로 YouTube APK 다운로드 후 설치

---

## 고급 사용법

### 1. 특정 단계부터 재개

설정 중 특정 단계에서 실패한 경우, 해당 디바이스만 재설정:

```bash
python single_device_setup.py --device FAILED_DEVICE_ID
```

### 2. 프록시 로드밸런싱

여러 프록시를 사용하여 부하 분산:

```json
{
  "proxy_profiles": [
    {"name": "Proxy_1", "server": "IP1", "port": 5075},
    {"name": "Proxy_2", "server": "IP2", "port": 4020},
    {"name": "Proxy_3", "server": "IP3", "port": 6080}
  ]
}
```

자동으로 Round-robin 방식으로 할당됩니다.

### 3. 스크린샷 저장

디버깅을 위해 각 단계별 스크린샷 저장:

```json
{
  "logging": {
    "save_screenshots": true,
    "screenshot_dir": "./screenshots/single_device_setup"
  }
}
```

### 4. 타임아웃 조정

네트워크 환경에 따라 타임아웃 조정:

```json
{
  "timeouts": {
    "wifi_connect": 60,
    "nekobox_install": 120,
    "youtube_install": 180
  }
}
```

---

## 참고 자료

### 관련 파일

- [single_device_setup.py](single_device_setup.py) - 단일 기기 설정 로직
- [batch_device_setup.py](batch_device_setup.py) - 전체 일괄 설정 로직
- [nekobox_profile_manager.py](nekobox_profile_manager.py) - NekoBox 프로필 구성
- [nekobox_vpn_controller.py](nekobox_vpn_controller.py) - NekoBox VPN 제어
- [wifi_auto_connector.py](wifi_auto_connector.py) - WiFi 자동 연결
- [youtube_apk_auto_installer.py](youtube_apk_auto_installer.py) - YouTube 자동 설치

### 로그 위치

- 콘솔 출력: 실시간 진행 상황
- 스크린샷: `./screenshots/single_device_setup/` 또는 `./screenshots/batch_device_setup/`

---

## 라이센스

이 시스템은 PhoneBoard 프로젝트의 일부입니다.
