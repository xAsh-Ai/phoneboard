# NekoBox 프로필 생성 실패 수정 완료

> NOTE (2025-10-29): `simple_nekobox_profile_creator.py` 는 `src/nekobox/_deprecated/` 로 이동되었습니다. 문서 내 경로는 당시 구조를 기준으로 합니다.

## 문제 상황
- GUI에서 VPN 연결 시 16대 디바이스 모두 "프록시 프로필 생성 실패" 발생
- 원인: UI Automator 기반 요소 감지가 실패함

## 해결 방법
기존 코드에 있던 **고정 좌표 방식** 자동화 코드(`simple_nekobox_profile_creator.py`)를 GUI에 통합

## 변경 사항

### 1. `gui/controllers.py` 수정

#### Import 추가
```python
from nekobox.simple_nekobox_profile_creator import SimpleNekoBoxProfileCreator, SimpleProxyProfile
```

#### `_connect_vpn_thread()` 메서드 수정
- **이전**: `NekoBoxProfileManager` (UI Automator 방식)
- **이후**: `SimpleNekoBoxProfileCreator` (고정 좌표 방식)

**변경된 로직**:
```python
# 2단계: 프록시 프로필 자동 생성 (고정 좌표 방식)
creator = SimpleNekoBoxProfileCreator(device_id)
simple_profile = SimpleProxyProfile(
    name=profile_name,
    server=proxy.ip,
    port=proxy.port,
    username=proxy.username,
    password=proxy.password
)

# 고정 좌표 기반 프로필 생성
if creator.create_profile(simple_profile):
    # 성공 로그
else:
    # 실패 로그
    return
```

## 고정 좌표 자동화 프로세스 (9단계)

`SimpleNekoBoxProfileCreator`가 수행하는 작업:

1. **NekoBox 실행**: `moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity`
2. **메뉴 버튼 클릭**: 우측 상단 "更多选项" (1010, 182)
3. **서버 구성 추가**: "添加服务器配置" (667, 210)
4. **수동 입력 선택**: "手动输入" (681, 882)
5. **SOCKS 타입 선택**: (540, 400)
6. **서버 IP 입력**: (540, 500) → `proxy.ip`
7. **포트 입력**: (540, 650) → `proxy.port`
8. **사용자명 입력**: (540, 800) → `proxy.username`
9. **비밀번호 입력**: (540, 950) → `proxy.password`
10. **저장**: `KEYCODE_BACK` (자동 저장)

## 장점

### UI Automator 방식 (이전)
- ❌ UI 요소를 찾지 못하면 실패
- ❌ 앱 버전/언어/UI 변경에 취약
- ❌ resource-id/content-desc 의존

### 고정 좌표 방식 (현재)
- ✅ 좌표만 맞으면 안정적 동작
- ✅ 빠른 실행 속도
- ✅ 기존 코드에서 검증된 방식
- ⚠️ 주의: 화면 해상도가 다르면 좌표 조정 필요

## 테스트 방법

1. **phoneboard.pyw 실행**
2. **디바이스 선택**
3. **"VPN 연결" 버튼 클릭**
4. **로그 패널 확인**:
   ```
   [INFO] 할당된 프록시: {ip}:{port}
   [INFO] 프록시 프로필 자동 생성 중... (고정 좌표 방식)
   [SimpleNekoBoxProfileCreator] [1/9] NekoBox 실행...
   [SimpleNekoBoxProfileCreator] [2/9] 메뉴 버튼 클릭...
   ...
   [SimpleNekoBoxProfileCreator] [9/9] 저장 중...
   [SUCCESS] ✅ 프록시 프로필 생성 완료
   [INFO] VPN 자동 연결 시작...
   [SUCCESS] ✅ VPN 연결 완료!
   ```

## 주의 사항

### 화면 해상도
현재 좌표는 **1080x1920 해상도** 기준입니다.
만약 다른 해상도 디바이스에서 실패하면 `simple_nekobox_profile_creator.py`의 좌표 수정 필요:

```python
# simple_nekobox_profile_creator.py
self._tap(1010, 182)  # 메뉴
self._tap(667, 210)   # 서버 구성 추가
self._tap(681, 882)   # 수동 입력
```

### 좌표 확인 방법
1. `debug_nekobox_ui.py` 실행
2. `nekobox_ui_debug.xml` 분석
3. 각 요소의 `bounds` 속성 확인
4. 중심점 계산: `((x1+x2)/2, (y1+y2)/2)`

## 파일 구조

```
phoneboard/
├── gui/
│   └── controllers.py              # ✅ 수정됨 (SimpleNekoBoxProfileCreator 통합)
├── src/
│   └── nekobox/
│       ├── simple_nekobox_profile_creator.py  # 🔧 사용 중 (고정 좌표 방식)
│       ├── nekobox_profile_manager.py         # ⚠️ 미사용 (UI Automator 방식)
│       └── nekobox_vpn_controller.py          # ✅ 사용 중 (VPN 연결/해제)
└── ip.txt                          # 프록시 목록
```

## 다음 단계

1. ✅ **고정 좌표 방식 통합 완료**
2. ⏳ **실제 디바이스 테스트** (16대)
3. ⏳ **좌표 미세 조정** (필요 시)
4. ⏳ **전체 자동화 플로우 검증**:
   - 프록시 할당 → 프로필 생성 → VPN 연결 → YouTube 자동화

## 참고 문서
- `simple_nekobox_profile_creator.py`: 고정 좌표 자동화 구현
- `debug_nekobox_ui.py`: UI 요소 분석 스크립트
- `NEKOBOX_FULL_AUTOMATION_COMPLETE.md`: 전체 자동화 가이드
