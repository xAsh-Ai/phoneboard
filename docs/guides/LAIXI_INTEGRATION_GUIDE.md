# Laixi Integration Guide

## 문제 상황

PhoneBoard GUI는 ADB 스캔 순서대로 디바이스를 1번부터 카운팅하지만, Laixi는 자체 번호 체계를 사용합니다.
이로 인해 GUI와 Laixi에서 디바이스 번호가 일치하지 않는 문제가 발생합니다.

## 해결 방법

### 방법 1: 자동 매핑 도구 사용 (권장)

`laixi_device_mapper_tool.py` 스크립트를 사용하여 대화형으로 디바이스를 매핑합니다.

#### 사용 방법:

```bash
python laixi_device_mapper_tool.py
```

#### 작동 과정:

1. ADB로 연결된 모든 디바이스를 스캔합니다
2. Laixi WebSocket 연결을 확인합니다
3. 각 디바이스에 순차적으로 Toast 메시지를 전송합니다
4. 사용자가 토스트 메시지를 본 디바이스의 Laixi 번호를 입력합니다
5. 모든 디바이스 매핑이 완료되면 `config/laixi_device_mapping.json` 파일을 생성합니다

#### 예시:

```
[Device 1/16] ADB ID: 988919484344525849
Sending toast to device...
  Enter Laixi device number for this device (1-16): 5
  Enter custom name (optional, press Enter to use '디바이스 5'): Worker-05
  [OK] Mapped: 988919484344525849 -> Laixi #5 (Worker-05)
```

### 방법 2: 수동 설정

`config/laixi_device_mapping.json` 파일을 직접 편집합니다.

#### 파일 형식:

```json
{
  "description": "Laixi 디바이스 번호 매핑 파일",
  "last_updated": "2025-10-29 15:00:00",
  "devices": {
    "988919484344525849": {
      "laixi_number": 5,
      "name": "Worker-05",
      "group": "Comment Workers"
    },
    "98891a424446354950": {
      "laixi_number": 1,
      "name": "Worker-01",
      "group": "Comment Workers"
    }
  }
}
```

#### 필드 설명:

- `laixi_number`: Laixi에서 표시되는 디바이스 번호
- `name`: GUI에 표시될 디바이스 이름 (선택)
- `group`: 디바이스 그룹 (선택)

## GUI 통합 방식

PhoneBoard GUI는 3단계 우선순위로 디바이스 정보를 가져옵니다:

### Priority 1: Laixi REST API (현재 사용 불가)
- URL: `http://localhost:8080`
- 상태: Laixi가 REST API를 제공하지 않음

### Priority 2: Laixi 매핑 파일 (현재 사용 중)
- 파일: `config/laixi_device_mapping.json`
- 상태: 수동 또는 자동 도구로 생성 필요

### Priority 3: 기본 번호 (Fallback)
- ADB 스캔 순서대로 1번부터 순차 번호 부여
- 매핑 파일이 없을 경우 사용됨

## 코드 구조

### 주요 파일:

1. **`laixi_device_mapper_tool.py`**: 대화형 매핑 도구
2. **`src/laixi/laixi_device_mapper.py`**: 매핑 파일 로더
3. **`src/laixi/laixi_api_client.py`**: REST API 클라이언트 (미사용)
4. **`gui/controllers.py`**: GUI 통합 로직
5. **`config/laixi_device_mapping.json`**: 매핑 데이터

### GUI에서 디바이스 정보 조회 흐름:

```python
# gui/controllers.py:_get_device_info()

# 1. Try Laixi REST API (if available)
laixi_info = self.laixi_client.get_device_info(device_id)

# 2. Try mapping file
if not laixi_info and self.laixi_mapper.is_available():
    mapper_info = self.laixi_mapper.get_device_info(device_id)

# 3. Fallback to sequential numbering
if not laixi_info:
    device_number = fallback_number
    display_name = f"디바이스 {device_number}"
```

## Laixi WebSocket API

### 연결 정보:
- URL: `ws://127.0.0.1:22221`
- 형식: JSON

### 지원되는 명령:

#### Toast 메시지 (연결 테스트용):
```json
{
  "action": "Toast",
  "comm": {
    "deviceIds": "all",  // 또는 특정 device_id
    "content": "메시지 내용"
  }
}
```

#### ADB 명령 실행:
```json
{
  "action": "ADB",
  "comm": {
    "deviceIds": "all",
    "command": "adb devices"
  }
}
```

#### 터치 이벤트:
```json
{
  "action": "PointerEvent",
  "comm": {
    "deviceIds": "device_id",
    "mask": 7,  // 0=press, 1=move, 2=release, 7=swipe down
    "x": "0.5",
    "y": "0.5"
  }
}
```

### 제한 사항:

Laixi WebSocket API는 **디바이스 메타데이터 조회 기능을 제공하지 않습니다**.
다음 명령들은 지원되지 않습니다:
- `GetDeviceList`
- `GetDevices`
- `DeviceInfo`
- `ListDevices`

따라서 디바이스 번호를 자동으로 가져올 수 없으며, 수동 매핑이 필요합니다.

## 테스트 스크립트

### WebSocket 연결 테스트:
```bash
python test_laixi_websocket.py
```

### 매핑 파일 테스트:
```python
from laixi.laixi_device_mapper import create_device_mapper

mapper = create_device_mapper()
device_info = mapper.get_device_info("988919484344525849")
print(device_info)  # {'laixi_number': 5, 'name': 'Worker-05', 'group': '...'}
```

## 문제 해결

### GUI에 여전히 "디바이스 1, 2, 3..."이 표시됨

**원인**: 매핑 파일이 기본값(순차 번호)으로 생성되어 있음

**해결**:
1. `python laixi_device_mapper_tool.py` 실행하여 재매핑
2. 또는 `config/laixi_device_mapping.json` 수동 편집
3. PhoneBoard GUI 재시작

### Laixi WebSocket 연결 실패

**확인 사항**:
1. Laixi 애플리케이션이 실행 중인지 확인
2. Laixi 설정에서 WebSocket API가 활성화되어 있는지 확인
3. 포트 22221이 다른 프로그램에서 사용 중이지 않은지 확인

### ADB 디바이스가 감지되지 않음

**확인 사항**:
1. `adb devices` 명령으로 디바이스 연결 확인
2. USB 디버깅이 활성화되어 있는지 확인
3. ADB 드라이버가 설치되어 있는지 확인

## 향후 개선 사항

1. **Laixi 설정 파일 직접 읽기**: Laixi의 내부 설정 파일을 찾아 자동으로 디바이스 번호 추출
2. **REST API 대안 찾기**: Laixi가 숨겨진 API나 로컬 데이터베이스를 사용하는지 조사
3. **GUI 통합 개선**: 매핑 도구를 GUI에 직접 통합
4. **자동 재매핑**: ADB 디바이스 변경 감지 시 자동으로 재매핑 제안
