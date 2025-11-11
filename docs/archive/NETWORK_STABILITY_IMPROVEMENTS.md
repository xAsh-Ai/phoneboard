# 네트워크 안정성 개선 가이드

## 개요

NekoBox VPN 및 WiFi 네트워크 연결의 안정성을 향상시키기 위한 개선 사항을 구현했습니다.

## 주요 개선 사항

### 1. WiFi 자동 연결 개선 (`wifi_auto_connector_improved.py`)

#### 보안 강화
- ✅ **환경 변수 기반 WiFi 설정**
  - 하드코딩된 자격증명 제거
  - `WIFI_CONFIG_1`, `WIFI_CONFIG_2`, ... 형식으로 환경 변수 사용
  - 형식: `WIFI_CONFIG_1=SSID:PASSWORD`

#### 안정성 향상
- ✅ **재시도 로직** (지수 백오프)
  - 최대 3회 재시도 (설정 가능)
  - 실패 시 2초, 4초, 8초 간격으로 재시도

- ✅ **배터리 최적화 제외**
  - NekoBox (`moe.nb4a`) 및 관련 앱 배터리 최적화 제외
  - VPN 프로세스가 OS에 의해 종료되지 않도록 방지

- ✅ **네트워크 품질 모니터링**
  - 연결 지연 시간 측정 (ping)
  - 패킷 손실률 측정
  - 품질 등급: EXCELLENT, GOOD, FAIR, POOR, UNUSABLE

#### 예외 처리
- ✅ **구체적인 예외 타입 구분**
  - `TimeoutExpired`: 타임아웃 오류
  - `Exception`: 일반 오류
  - 각 예외에 대한 적절한 처리 및 로깅

#### 설정 가능한 타임아웃
- ✅ **NetworkConfig 클래스**로 모든 타임아웃 설정 가능
  ```python
  config = NetworkConfig(
      max_retries=3,
      wifi_scan_timeout=15,
      wifi_connect_timeout=15,
      connection_verify_timeout=10
  )
  ```

### 2. NekoBox 프록시 테스트 개선 (`test_nekobox_proxy_improved.py`)

#### 안정성 향상
- ✅ **대기 시간 증가**
  - VPN 연결 후 대기: 7초 → 20초
  - 프록시 연결이 안정화될 시간 확보

- ✅ **UI 다이얼로그 처리 개선**
  - `wait_for_dialog_close()` 함수로 다이얼로그 닫힘 확인
  - 입력 필드 클리어 강화 (30 → 40 DEL 키)

#### 정확성 향상
- ✅ **브라우저 테스트 추가**
  - m.naver.com 로딩 테스트
  - 실제 웹 페이지 로딩으로 프록시 작동 확인

- ✅ **개선된 성공 여부 판단**
  - Success 메시지 확인
  - 실제 트래픽 확인 (정규식으로 KB/MB 추출)
  - 0B/s 체크로 실패 감지

#### 재시도 로직
- ✅ **프록시별 재시도**
  - 최대 2회 재시도
  - 실패 시 5초 대기 후 재시도
  - 성공하면 즉시 다음 프록시로

## 사용 방법

### WiFi 자동 연결 (개선 버전)

#### 1. 환경 변수 설정 (선택 사항)

**Windows PowerShell:**
```powershell
$env:WIFI_CONFIG_1 = "MyWiFi:password123"
$env:WIFI_CONFIG_2 = "GuestWiFi:"  # 개방형 WiFi (비밀번호 없음)
```

**Windows CMD:**
```cmd
set WIFI_CONFIG_1=MyWiFi:password123
set WIFI_CONFIG_2=GuestWiFi:
```

**Linux/Mac:**
```bash
export WIFI_CONFIG_1="MyWiFi:password123"
export WIFI_CONFIG_2="GuestWiFi:"
```

#### 2. Python 코드에서 사용

```python
from adapters.app_logger import AppLogger
from wifi_auto_connector_improved import (
    setup_network_for_phoneboard_improved,
    NetworkConfig
)

logger = AppLogger()

# 설정 커스터마이징
config = NetworkConfig(
    max_retries=3,
    wifi_scan_timeout=15,
    wifi_connect_timeout=15,
    ping_count=3
)

# 디바이스 목록
device_ids = ["device1", "device2", "device3"]

# 네트워크 설정
results = setup_network_for_phoneboard_improved(device_ids, logger, config)

# 결과 확인
for device_id, status in results.items():
    if status.connected:
        print(f"{device_id}: 연결됨 - {status.network_type.value}")
        print(f"  품질: {status.quality.value}")
        print(f"  지연: {status.latency_ms}ms")
    else:
        print(f"{device_id}: 연결 실패")
```

### NekoBox 프록시 테스트 (개선 버전)

```bash
python test_nekobox_proxy_improved.py
```

**결과:**
- 각 프록시별 상태 출력
- 작동하는 프록시 목록
- `proxy_test_results_improved.json` 파일에 상세 결과 저장

## 설정 가능한 파라미터

### NetworkConfig

| 파라미터 | 기본값 | 설명 |
|---------|--------|------|
| `max_retries` | 3 | 최대 재시도 횟수 |
| `retry_delay_base` | 2 | 재시도 간격 (초, 지수 백오프) |
| `wifi_enable_timeout` | 5 | WiFi 활성화 타임아웃 (초) |
| `wifi_scan_timeout` | 15 | WiFi 스캔 타임아웃 (초) |
| `wifi_connect_timeout` | 15 | WiFi 연결 타임아웃 (초) |
| `connection_verify_timeout` | 10 | 연결 확인 타임아웃 (초) |
| `ping_count` | 3 | Ping 테스트 횟수 |
| `ping_timeout` | 5 | Ping 타임아웃 (초) |
| `battery_optimize_exclude_apps` | ["moe.nb4a", ...] | 배터리 최적화 제외 앱 목록 |

### 프록시 테스트 설정

`test_nekobox_proxy_improved.py` 파일에서 직접 수정:

```python
MAX_RETRIES = 2  # 프록시별 재시도 횟수
CONNECTION_WAIT_TIME = 20  # VPN 연결 대기 시간 (초)
BROWSER_TEST_TIMEOUT = 30  # 브라우저 테스트 타임아웃 (초)
```

## 네트워크 품질 등급

| 등급 | 지연 시간 | 패킷 손실 | 설명 |
|------|-----------|-----------|------|
| EXCELLENT | < 50ms | 0% | 최상 |
| GOOD | < 100ms | < 5% | 양호 |
| FAIR | < 200ms | < 10% | 보통 |
| POOR | < 500ms | < 20% | 나쁨 |
| UNUSABLE | ≥ 500ms | ≥ 20% | 사용 불가 |

## 에러 핸들링

### WiFi 연결 실패 시

1. **환경 변수 확인**: WiFi 자격증명이 올바른지 확인
2. **디바이스 상태 확인**: `adb devices`로 연결 상태 확인
3. **수동 연결 시도**: 디바이스에서 수동으로 WiFi 연결 테스트
4. **로그 확인**: AppLogger 로그에서 상세 오류 확인

### 프록시 연결 실패 시

1. **프록시 서버 상태 확인**: 프록시 서버가 실행 중인지 확인
2. **방화벽 설정**: 네트워크 방화벽이 SOCKS5 트래픽을 차단하지 않는지 확인
3. **자격증명 확인**: USERNAME/PASSWORD가 올바른지 확인
4. **수동 테스트**: PC에서 curl로 프록시 테스트
   ```bash
   curl -x socks5://nicegolf:1234@211.254.24.120:4020 http://ipinfo.io/ip
   ```

## 성능 최적화 팁

### 1. 배터리 최적화 제외
- Android 설정에서 수동으로도 설정 가능
- 설정 > 배터리 > 배터리 최적화 > NekoBox 제외

### 2. WiFi 스캔 간격 조정
- 네트워크가 안정적이면 `wifi_scan_timeout` 감소 가능
- 네트워크가 불안정하면 증가 권장

### 3. 재시도 횟수 조정
- 안정적인 환경: `max_retries = 1`
- 불안정한 환경: `max_retries = 5`

### 4. 프록시 테스트 병렬화
- 여러 디바이스에서 동시에 다른 프록시 테스트 가능
- 각 디바이스에 DEVICE_ID 할당

## 문제 해결

### 문제: WiFi 연결은 되지만 인터넷 불가

**해결:**
1. DNS 설정 확인
2. 게이트웨이 설정 확인
3. 프록시/VPN 충돌 확인

### 문제: NekoBox VPN이 자동으로 연결 해제됨

**해결:**
1. 배터리 최적화 제외 확인
2. Android Doze 모드 확인
3. 백그라운드 제한 해제

### 문제: 프록시 테스트에서 모든 프록시 실패

**해결:**
1. 네트워크 연결 상태 확인 (WiFi/모바일 데이터)
2. NekoBox 앱 업데이트 확인
3. 프록시 서버 상태 확인 (PC에서 curl 테스트)
4. 방화벽/ISP 차단 확인

## 참고 자료

- [NekoBox GitHub](https://github.com/MatsuriDayo/NekoBoxForAndroid)
- [NekoBox Documentation](https://matsuridayo.github.io/)
- [Perplexity 검색 결과: NekoBox Best Practices](#)

## 라이센스

이 개선 사항은 PhoneBoard 프로젝트의 일부입니다.
