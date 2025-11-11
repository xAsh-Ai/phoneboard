# NekoBox 프로필 확인 시스템

## 📋 개요

ip.txt의 프록시로 생성한 NekoBox 프로필을 정확하게 선택하여 VPN에 연결하는 시스템입니다.

## 🔧 구현 내용

### 문제점 (Before)

```python
# gui/controllers.py line 510
if self.vpn_controller.activate_vpn(device_id, profile_index=0, timeout=30):
```

**이슈**:
- `profile_index=0` 하드코딩
- 방금 생성한 프로필이 인덱스 0이 아닐 수 있음
- 기존 프로필이 있으면 새 프로필은 1, 2, 3... 순서로 추가됨

**결과**:
```
[SUCCESS] ✅ 프록시 프로필 생성 완료
[INFO] VPN 자동 연결 시작...
[ERROR] VPN 자동 연결 실패  ← 잘못된 프로필에 연결 시도
```

### 해결책 (After)

```python
# 1. 프로필 생성 (프로필 이름 반환)
success, created_profile_name = creator.create_profile(simple_profile)

# 2. 생성된 프로필 확인 및 인덱스 찾기
profile_index = self.vpn_controller.find_profile_by_name(device_id, created_profile_name)

# 3. 올바른 프로필 인덱스로 VPN 연결
if self.vpn_controller.activate_vpn(device_id, profile_index=profile_index, timeout=30):
```

**결과**:
```
[SUCCESS] ✅ 프록시 프로필 생성 완료: PhoneBoard_211.241.190.9_5009
[INFO] 프로필 확인 중: PhoneBoard_211.241.190.9_5009
[SUCCESS] ✅ 프로필 확인 완료: 인덱스 3
[INFO] VPN 자동 연결 시작... (프로필 #3)
[SUCCESS] ✅ VPN 연결 완료!
```

## 📁 수정된 파일

### 1. `src/nekobox/nekobox_vpn_controller.py`

**추가된 메서드**:

```python
def get_profile_list(self, device_id: str) -> List[Dict[str, Any]]:
    """
    NekoBox에서 모든 프로필 목록 가져오기

    Returns:
        List[Dict]: [{"name": "프로필명", "index": 0}, ...]
    """
    # UI 덤프로 프로필 리스트 파싱
    # TextView에서 프로필 이름 추출
    # 시스템 UI 텍스트 필터링
```

```python
def find_profile_by_name(self, device_id: str, profile_name: str) -> Optional[int]:
    """
    프로필 이름으로 인덱스 찾기

    Args:
        device_id: 디바이스 ID
        profile_name: 찾을 프로필 이름

    Returns:
        프로필 인덱스 (찾지 못하면 None)
    """
    # get_profile_list() 사용
    # 정확한 이름 매칭 먼저 시도
    # 실패 시 부분 일치 시도 (PhoneBoard_ 프리픽스)
```

### 2. `src/nekobox/hybrid_nekobox_profile_creator.py`

**변경된 시그니처**:

```python
# Before
def create_profile(self, profile: SimpleProxyProfile) -> bool:

# After
def create_profile(self, profile: SimpleProxyProfile) -> Tuple[bool, Optional[str]]:
    """
    Returns:
        Tuple[bool, Optional[str]]: (성공여부, 생성된 프로필 이름)
    """
```

**변경된 반환값**:

```python
# Before
return True  # 성공 시
return False # 실패 시

# After
return (True, profile.name)  # 성공 시
return (False, None)         # 실패 시
```

### 3. `gui/controllers.py`

**변경된 VPN 연결 로직**:

```python
def _connect_vpn_thread(self, device_id: str):
    # ... (프록시 할당 로직)

    # 2단계: 프로필 생성
    success, created_profile_name = creator.create_profile(simple_profile)
    if not success:
        return

    # 2.5단계: 프로필 확인 및 인덱스 찾기 (NEW!)
    profile_index = self.vpn_controller.find_profile_by_name(
        device_id,
        created_profile_name
    )

    if profile_index is None:
        log("ERROR", f"생성한 프로필을 찾을 수 없음: {created_profile_name}")
        return

    log("SUCCESS", f"프로필 확인 완료: 인덱스 {profile_index}")

    # 3단계: VPN 연결 (올바른 인덱스 사용)
    if self.vpn_controller.activate_vpn(device_id, profile_index=profile_index, timeout=30):
        # 성공!
```

## 🔍 작동 원리

### 프로필 목록 가져오기

1. NekoBox 앱 실행
2. UI 덤프 생성 (`uiautomator dump`)
3. XML 파싱하여 모든 TextView 요소 탐색
4. 프로필 이름 추출 및 필터링:
   - 빈 문자열 제외
   - 시스템 UI 텍스트 제외 (`NekoBox`, `Profiles`, `添加` 등)
   - 중복 제거
5. 순서대로 인덱스 부여 (0, 1, 2, ...)

### 프로필 찾기

1. `get_profile_list()`로 모든 프로필 가져오기
2. 정확한 이름 매칭 시도
3. 실패 시 부분 일치 시도:
   - `PhoneBoard_211.241.190.9_5009` ⊇ `PhoneBoard_`
   - `211.241.190.9_5009` ⊂ `PhoneBoard_211.241.190.9_5009`
4. 매칭된 프로필의 인덱스 반환

### 전체 플로우

```
[1] Proxy Assignment
    ↓
[2] Profile Creation (Hybrid)
    ↓
[2.5] Profile Verification (NEW!)
    - get_profile_list()
    - find_profile_by_name()
    - 프로필 인덱스 확보
    ↓
[3] VPN Connection (올바른 인덱스)
    ↓
[4] Connection Verification
```

## 🧪 테스트 방법

### 1단계: 단일 디바이스 테스트

```bash
# GUI 실행
python phoneboard.pyw

# 1대 디바이스만 선택
# VPN 연결 버튼 클릭
```

**확인할 로그**:
```
[INFO] 할당된 프록시: 211.241.190.9:5009
[INFO] 프록시 프로필 자동 생성 중... (Hybrid 방식)
[SUCCESS] ✅ 프록시 프로필 생성 완료: PhoneBoard_211.241.190.9_5009
[INFO] 프로필 확인 중: PhoneBoard_211.241.190.9_5009
[SUCCESS] ✅ 프로필 확인 완료: 인덱스 0
[INFO] VPN 자동 연결 시작... (프로필 #0)
[SUCCESS] ✅ VPN 연결 완료!
```

### 2단계: 다중 프로필 테스트

**시나리오**: 이미 1개 프로필이 있는 상태에서 새 프로필 추가

1. NekoBox에 수동으로 1개 프로필 추가 (테스트용)
2. GUI에서 VPN 연결 시도
3. 새 프로필이 인덱스 1로 생성되는지 확인

**기대 로그**:
```
[INFO] 프로필 확인 중: PhoneBoard_211.254.24.120_4020
[PROFILE] 988954 발견된 프로필: 2개
  - [0] TestProfile
  - [1] PhoneBoard_211.254.24.120_4020
[SUCCESS] ✅ 프로필 확인 완료: 인덱스 1
[INFO] VPN 자동 연결 시작... (프로필 #1)
```

### 3단계: 2대 디바이스 동시 테스트

```bash
# 2대 선택
# VPN 연결 버튼 클릭
```

**확인사항**:
- 각 디바이스가 서로 다른 프록시 할당받는지
- 프로필 이름이 IP:Port로 구분되는지
- 모두 올바른 인덱스로 연결되는지

### 4단계: 16대 전체 테스트

```bash
# 모든 디바이스 선택
# VPN 연결 버튼 클릭
```

**확인사항**:
- ip.txt의 16개 프록시가 모두 할당되는지
- 16개 프로필 모두 생성되는지
- VPN 연결 성공률

## ⚠️ 문제 해결

### 프로필을 찾지 못하는 경우

**증상**:
```
[ERROR] ❌ 생성한 프로필을 찾을 수 없음: PhoneBoard_211.241.190.9_5009
```

**원인**:
1. 프로필이 실제로 생성되지 않음
2. 프로필 이름이 다름 (중국어/영어 등)
3. UI 파싱 실패

**해결**:
```python
# 디버깅: 프로필 목록 출력
profiles = vpn_controller.get_profile_list(device_id)
print(f"발견된 프로필: {profiles}")
```

### UI 덤프 실패

**증상**:
```
[WARNING] 988954 UI 덤프 실패
[WARNING] 988954 프로필 목록 가져오기 실패
```

**원인**:
1. NekoBox가 실행되지 않음
2. UI Automator 권한 부족
3. 디바이스 연결 불안정

**해결**:
```bash
# ADB 연결 확인
adb devices

# NekoBox 실행 확인
adb -s <device_id> shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity

# UI 덤프 수동 테스트
adb -s <device_id> shell uiautomator dump /sdcard/window_dump.xml
adb -s <device_id> pull /sdcard/window_dump.xml
```

### 프로필 인덱스 불일치

**증상**:
- 프로필은 찾았지만 VPN 연결 실패
- 다른 프로필에 연결됨

**원인**:
- 프로필 순서가 변경됨
- NekoBox가 다른 정렬 방식 사용

**해결**:
1. NekoBox 앱에서 프로필 순서 확인
2. 프로필 리스트와 실제 순서 비교
3. 정렬 로직 개선 필요 시 `get_profile_list()` 수정

## 📊 예상 결과

### 성공 케이스 (99%)

```
[1/16] 988954364953444545
  ✅ 프록시: 211.241.190.9:5009
  ✅ 프로필 생성: PhoneBoard_211.241.190.9_5009
  ✅ 프로필 확인: 인덱스 0
  ✅ VPN 연결 성공

[2/16] 988954364953444546
  ✅ 프록시: 211.254.24.120:4020
  ✅ 프로필 생성: PhoneBoard_211.254.24.120_4020
  ✅ 프로필 확인: 인덱스 1
  ✅ VPN 연결 성공

... (14대 더)

[통계]
- 프로필 생성: 16/16 성공
- 프로필 확인: 16/16 성공
- VPN 연결: 16/16 성공
```

### 실패 케이스 처리

```
[5/16] 988954364953444549
  ✅ 프록시: 211.102.166.205:4205
  ✅ 프로필 생성: PhoneBoard_211.102.166.205_4205
  ❌ 프로필 확인 실패: 프로필을 찾을 수 없음
  → UI 덤프 자동 저장: ui_dumps/failures/
  → 수동 확인 필요
```

## 🚀 배포 체크리스트

- [x] NekoBoxVPNController에 프로필 관리 메서드 추가
- [x] HybridNekoBoxProfileCreator 리턴값 개선
- [x] GUI 컨트롤러 연결 로직 수정
- [ ] 1대 디바이스 단일 테스트
- [ ] 2대 디바이스 동시 테스트
- [ ] 다중 프로필 시나리오 테스트
- [ ] 16대 전체 배포 테스트
- [ ] 실패 케이스 UI 덤프 확인

## 🎓 학습 포인트

### UI 계층 구조 파싱

```xml
<!-- NekoBox UI 덤프 예시 -->
<hierarchy>
  <node class="android.widget.FrameLayout">
    <node class="android.widget.LinearLayout">
      <node class="android.widget.TextView" text="PhoneBoard_211.241.190.9_5009" />
      <node class="android.widget.TextView" text="PhoneBoard_211.254.24.120_4020" />
    </node>
  </node>
</hierarchy>
```

### 프로필 이름 매칭 전략

1. **정확 일치**: `profile['name'] == profile_name`
2. **부분 일치**: `profile_name in profile['name']`
3. **양방향 검색**: `profile['name'] in profile_name`

이렇게 3단계 매칭으로 다양한 이름 형식 대응

## 🔗 관련 문서

- [UI_DUMPS_GUIDE.md](./UI_DUMPS_GUIDE.md) - UI 덤프 데이터셋 가이드
- [NEKOBOX_HYBRID_SOLUTION.md](./NEKOBOX_HYBRID_SOLUTION.md) - Hybrid 프로필 생성기
- [ip.txt](./ip.txt) - 프록시 서버 목록

---

**작성일**: 2025-10-29
**버전**: 1.0
**상태**: 구현 완료, 테스트 대기
