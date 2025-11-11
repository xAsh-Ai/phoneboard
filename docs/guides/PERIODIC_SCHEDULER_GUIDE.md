# Profile Health Checker & Periodic Scheduler 사용 가이드

## 개요

주기적으로 모든 Android 디바이스의 NekoBox 프로필 상태를 검증하고, 누락된 프로필을 자동으로 복구하는 시스템입니다.

## 주요 기능

### 1. Profile Health Checker
- 모든 연결된 디바이스의 프로필 존재 여부 검증
- UI 덤프 분석을 통한 정확한 검증
- 누락된 프로필 자동 복구 (선택사항)
- 검증 결과 JSON 로그 저장

### 2. Periodic Scheduler
- 설정한 주기마다 자동으로 건강 체크 실행
- 검증 결과 로깅 및 통계 수집
- 실패 시 자동 재시도 및 알림

## 설치

```bash
# 필요한 패키지 설치
pip install schedule

# 또는 requirements.txt로 일괄 설치
pip install -r requirements.txt
```

## 사용법

### 1회성 건강 체크

```bash
# 기본 실행 (자동 복구 활성화)
python -m src.monitoring.profile_health_checker

# 자동 복구 비활성화 (검증만)
python -m src.monitoring.profile_health_checker --no-restore

# 커스텀 서버 설정
python -m src.monitoring.profile_health_checker \
    --server 211.254.24.43 \
    --port 4020 \
    --username nicegolf \
    --password 1234
```

### 주기적 스케줄러 실행

```bash
# 기본 실행 (24시간마다 검증)
python -m src.monitoring.periodic_scheduler

# 검증 주기 설정 (6시간마다)
python -m src.monitoring.periodic_scheduler --interval 6

# 시작 시 즉시 검증 건너뛰기
python -m src.monitoring.periodic_scheduler --no-immediate

# 커스텀 로그 디렉토리
python -m src.monitoring.periodic_scheduler --log-dir my_logs

# 모든 옵션 조합
python -m src.monitoring.periodic_scheduler \
    --interval 12 \
    --server 211.254.24.43 \
    --port 4020 \
    --username nicegolf \
    --password 1234 \
    --log-dir logs
```

### Python 코드에서 사용

#### Health Checker

```python
from src.monitoring.profile_health_checker import ProfileHealthChecker

# 초기화
profile_config = {
    'server': '211.254.24.43',
    'port': 4020,
    'username': 'nicegolf',
    'password': '1234'
}

checker = ProfileHealthChecker(profile_config=profile_config)

# 검증 실행 (자동 복구 활성화)
results = checker.run_health_check(auto_restore=True)

# 결과 확인
print(f"전체 디바이스: {results['total_devices']}")
print(f"정상: {len(results['healthy'])}")
print(f"누락: {len(results['missing'])}")
print(f"복구 성공: {len(results['restored'])}")
print(f"복구 실패: {len(results['failed_restore'])}")
```

#### Periodic Scheduler

```python
from src.monitoring.periodic_scheduler import PeriodicProfileScheduler

# 초기화
scheduler = PeriodicProfileScheduler(
    check_interval_hours=24,  # 24시간마다
    profile_config=profile_config,
    log_dir="logs",
    enable_logging=True
)

# 스케줄러 시작 (Ctrl+C로 종료)
scheduler.start(run_immediately=True)
```

## 로그 및 결과

### 로그 파일

스케줄러는 다음 로그 파일들을 생성합니다:

```
logs/
├── scheduler_20251031.log          # 일일 스케줄러 로그
├── health_check_20251031_120000.json  # 검증 결과 JSON
├── health_check_20251031_180000.json
└── ...
```

### 검증 결과 JSON 구조

```json
{
  "timestamp": "2025-10-31T12:00:00.000000",
  "total_devices": 15,
  "healthy": ["988919484344525849", ...],
  "missing": [],
  "restored": [],
  "failed_restore": []
}
```

## 출력 예시

### Health Checker 출력

```
================================================================================
[PROFILE HEALTH CHECK] 2025-10-31 12:00:00
================================================================================
Total devices: 15

[1/15] Checking device 5849...
  [OK] Profile OK
[2/15] Checking device 4950...
  [OK] Profile OK
...

================================================================================
[SUMMARY]
================================================================================
  Healthy: 15/15
  Missing: 0/15
================================================================================
```

### Scheduler 출력

```
================================================================================
PROFILE HEALTH SCHEDULER STARTING
================================================================================
Check interval: Every 24 hours
Profile config: 211.254.24.43:4020
Log directory: c:\...\phoneboard\logs
================================================================================
Running initial health check...
...
Next scheduled run: 2025-11-01 12:00:00
```

## 자동화 (Windows Task Scheduler)

Windows에서 스케줄러를 백그라운드 서비스로 실행:

1. **배치 스크립트 생성** (`start_scheduler.bat`):
```batch
@echo off
cd /d "C:\path\to\phoneboard"
python -m src.monitoring.periodic_scheduler --interval 24
pause
```

2. **작업 스케줄러 등록**:
   - Windows 검색 → "작업 스케줄러"
   - "기본 작업 만들기"
   - 트리거: "Windows 시작 시"
   - 동작: `start_scheduler.bat` 실행

## 주의사항

1. **ADB 연결 확인**: 모든 디바이스가 ADB로 연결되어 있어야 합니다
2. **Display 설정**: 자동 복구 시 display density를 560으로 변경합니다
3. **실행 시간**: 15개 디바이스 기준 약 2-3분 소요
4. **동시 실행 금지**: 여러 스케줄러를 동시에 실행하지 마세요

## 문제 해결

### 복구 실패 시

```python
# 개별 디바이스 수동 복구
from src.nekobox.deployment.batch_deployer import BatchNekoBoxDeployment

deployer = BatchNekoBoxDeployment()
deployer.deploy_to_single_device('디바이스ID', profile_config)
```

### 로그 확인

```bash
# 최근 로그 확인
cat logs/scheduler_$(date +%Y%m%d).log

# 실패한 디바이스 찾기
grep "FAILED" logs/scheduler_*.log
```

## 중앙 서버 API 통합 (향후)

향후 중앙 서버 개발 시 다음과 같이 통합 가능:

```python
# health_checker.py에 추가
def send_results_to_server(self, results):
    """검증 결과를 중앙 서버로 전송"""
    import requests

    response = requests.post(
        'http://central-server/api/health-reports',
        json=results,
        headers={'Authorization': 'Bearer YOUR_TOKEN'}
    )
    return response.json()
```

## 관련 파일

- `src/monitoring/profile_health_checker.py` - 건강 체크 로직
- `src/monitoring/periodic_scheduler.py` - 주기적 스케줄러
- `src/nekobox/deployment/batch_deployer.py` - 프로필 배포 (표준화 포함)
- `test_health_checker.py` - 테스트 스크립트

## 더 보기

- [NekoBox 프로필 배포 가이드](VERIFIED_AUTOMATION_GUIDE.md)
- [Device 표준화 가이드](../analysis/NEKOBOX_COMPLETE_ANALYSIS.md)
