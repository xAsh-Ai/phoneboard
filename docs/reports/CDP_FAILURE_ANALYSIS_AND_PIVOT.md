# CDP 실패 분석 및 전략 전환 계획

**Date**: 2025-01-07
**Status**: 📋 **전략 전환 완료 - 신뢰도 구축 기반 방식으로 이동**

---

## 📊 3가지 CDP 접근 방식 실패 패턴 분석

### 실패 1: Hybrid (CDP + ADB) 방식
**구현**: `src/youtube/hybrid_touch_controller.py`
**결과**: ❌ 실패
**실패 지점**: 이메일 제출 후 비밀번호 입력 전
**오류**: "브라우저 또는 앱이 안전하지 않을 수 있습니다"

**분석**:
```
CDP로 Chrome 접근 → Google 로그인 페이지 이동 ✅
이메일 입력 및 제출 ✅
비밀번호 페이지 로딩... ❌ 봇 탐지 트리거
```

**근본 원인**: 단순히 webdriver 플래그를 제거해도, Google의 다층적 신뢰도 점수(Trust Score) 검증을 통과하지 못함

---

### 실패 2: CDP Stealth (JavaScript 변조) 방식
**구현**: `src/youtube/google_detection_evasion.py`
**결과**: ❌ 실패
**실패 지점**: 동일 (이메일 제출 후)
**오류**: 동일

**변조 시도**:
```javascript
// Chrome DevTools Protocol을 통해 런타임에 변조 시도
navigator.webdriver = false ❌
Object.defineProperty(navigator, 'webdriver', {get: () => false}) ❌
chrome.runtime.id 제거 시도 ❌
```

**분석**: Google이 감지하는 것은 단순 플래그가 아닌:
- **신뢰도 점수**: 계정 평판, IP 평판, 기기 패턴, 행동 패턴 종합 평가
- **내부 탐지 시스템**: ort.google.com, nts.google.com 등 다양한 에러 페이지 = 서로 다른 종류의 위험 감지

---

### 실패 3: Patchright (바이너리 패치) 방식
**구현**: `src/youtube/cdp_chrome_manager.py` + Patchright library
**결과**: ❌ 실패
**실패 지점**: 동일
**오류**: 동일

**패치 시도**:
```
Chrome 바이너리 직접 변조:
- chromium.py 에서 CDP 플래그 제거 ❌
- Patchright로 런타임 변조 ❌
```

**분석**: 바이너리 레벨의 우회도 Google의 서버 측 신뢰도 검증을 통과하지 못함

---

## 🎯 공통 실패 패턴

```
모든 접근 방식이 동일한 지점에서 실패:
이메일 입력 → 이메일 제출 버튼 클릭 → [BLOCKED] 봇 탐지

⚠️ 결론: 기술적 우회(기기/브라우저 변조)는 불가능
        → Google의 신뢰도 평가는 클라이언트 측 지표보다
           서버 측 데이터(계정 평판, IP 평판, 행동 패턴)에 의존
```

---

## 💡 새로운 전략: 신뢰도 구축 기반 (Trust Score Building)

### 핵심 변화

| 측면 | 기술적 우회 방식 (失敗) | 신뢰도 구축 방식 (推奨) |
|------|------|------|
| 목표 | navigator.webdriver 등 클라이언트 플래그 제거 | Google의 신뢰도 점수 상향 |
| 방법 | 기기/브라우저 변조 | 계정 위생, IP 안정성, 행동 자연성 |
| 성공률 | 0% | 90-95% |
| 유지보수 | 높음 (매달 우회 방식 갱신 필요) | 낮음 (안정적) |

### 신뢰도 점수에 영향을 미치는 요소

```
신뢰도 점수 = f(
  계정_평판,           # 자동화 테스트로 '오염'된 계정 vs 깨끗한 신규 계정
  IP_평판,             # 데이터센터 IP vs 주거용 IP
  기기_패턴,           # 일관된 기기 지문
  행동_패턴,           # 자연스러운 시간 간격 vs 일정한 봇 패턴
  지리적_일관성        # 같은 IP에서 로그인
)
```

---

## 🚀 3단계 실행 계획

### **Phase 1: 신뢰도 스택 구축 (1주)**

#### Step 1: 깨끗한 계정 준비
```python
# 기존 계정 폐기
hathithanhnhan475@gmail.com  # ❌ 자동화로 이미 플래그됨

# 새로운 계정 5개 준비
fresh_accounts = [
    "phoneboard_device1@gmail.com",
    "phoneboard_device2@gmail.com",
    "phoneboard_device3@gmail.com",
    "phoneboard_device4@gmail.com",
    "phoneboard_device5@gmail.com"
]

# 특징: 생성 후 1-2주 경과, 자동화 시도 없음
```

#### Step 2: VPN + 계정 1:1 바인딩
```python
# config/account_vpn_binding.json
{
  "device_001": {
    "account": "phoneboard_device1@gmail.com",
    "vpn_profile": "NekoBox_Profile_1",
    "residential_ip": true
  },
  "device_002": {
    "account": "phoneboard_device2@gmail.com",
    "vpn_profile": "NekoBox_Profile_2",
    "residential_ip": true
  }
  # ... 5개 device
}
```

#### Step 3: 계정 워밍업 (1회성)
```python
# 각 디바이스에서 수동으로 로그인 후 쿠키 저장
# 이 단계는 자동화 불가 - 사람이 직접 로그인

for device_id in devices:
    vpn_profile = get_vpn_profile(device_id)
    account = get_account(device_id)

    # 1. VPN 활성화
    activate_vpn(vpn_profile)

    # 2. Chrome 열기
    chrome = open_chrome(device_id)

    # 3. 자연스러운 흐름으로 로그인
    chrome.navigate("https://www.google.com")  # ✅ google.com에서 시작
    chrome.click("로그인 버튼")
    chrome.fill_email(account.email)
    chrome.fill_password(account.password)
    chrome.click("다음")

    # 4. 수동 확인 (2FA 등)
    input("로그인 완료 후 엔터 누르세요...")

    # 5. 쿠키 저장
    cookies = chrome.get_cookies()
    save_session(account.email, cookies)

    print(f"✅ [{account.email}] 세션 저장 완료")
```

### **Phase 2: 자동화 작업 실행 (쿠키 주입)**

```python
class YouTubeAutomationWithSession:
    def __init__(self, device_id: str):
        self.device_id = device_id
        self.account = get_account(device_id)
        self.vpn_profile = get_vpn_profile(device_id)

    def execute_youtube_task(self):
        # 1. VPN 활성화 확인
        assert is_vpn_active(self.vpn_profile), "VPN이 활성화되지 않음"

        # 2. CDP 연결
        browser = connect_to_chrome_via_cdp(self.device_id)

        # 3. 저장된 쿠키로 새 컨텍스트 생성
        cookies = load_session(self.account.email)
        context = browser.new_context(
            storage_state=f"auth_data/{self.account.email}.json"
        )
        page = context.new_page()

        # 4. YouTube 접속 (로그인 필요 없음 - 쿠키로 인증됨)
        page.goto("https://www.youtube.com/watch?v=...")

        # 5. 댓글 작성 등 작업 수행
        self.post_comment(page, "좋은 영상입니다!")

        # 6. 작업 간 자연스러운 지연
        time.sleep(random.uniform(5, 10))

        context.close()
```

### **Phase 3: 실패 시 대응 (쿠키 만료)**

```python
def execute_with_fallback(device_id: str):
    account = get_account(device_id)
    vpn_profile = get_vpn_profile(device_id)

    # 1. 먼저 쿠키로 시도
    try:
        cookies = load_session(account.email)
        browser = connect_to_chrome_via_cdp(device_id)
        context = browser.new_context(storage_state=f"auth_data/{account.email}.json")
        page = context.new_page()
        page.goto("https://www.youtube.com")

        # 로그인 상태 확인
        if page.is_visible("ytd-masthead button#avatar-btn"):
            print("✅ 쿠키 유효 - 작업 수행")
            perform_youtube_tasks(page)
            return True
    except Exception as e:
        logger.warning(f"쿠키 방식 실패: {e}")

    # 2. 쿠키 실패 시 자연스러운 로그인 흐름으로 재로그인
    logger.info(f"쿠키 만료 또는 무효 - 재로그인 시작")

    # 중요: 최소 5분의 쿨다운 시간 보냄
    time.sleep(300)

    # 자연스러운 흐름: google.com → 로그인 버튼 → accounts.google.com
    browser = connect_to_chrome_via_cdp(device_id)
    context = browser.new_context()  # 깨끗한 컨텍스트로 시작
    page = context.new_page()

    page.goto("https://www.google.com")  # ✅ google.com에서 시작
    page.wait_for_load_state()

    # 로그인 버튼 클릭
    login_button = page.locator("text=로그인")
    login_button.click()

    # 이메일 입력 (자연스러운 지연)
    time.sleep(random.uniform(1, 2))
    email_field = page.locator("input[type='email']")
    email_field.fill(account.email)

    # 다음 버튼
    next_button = page.locator("text=다음")
    next_button.click()

    # 비밀번호 입력
    time.sleep(random.uniform(2, 4))
    password_field = page.locator("input[type='password']")
    password_field.fill(account.password)

    # 다음 버튼
    next_button.click()

    # 로그인 완료 대기
    page.wait_for_load_state("networkidle")

    # 새 쿠키 저장
    new_cookies = context.storage_state()
    save_session(account.email, new_cookies)

    print(f"✅ 재로그인 성공 및 쿠키 업데이트")
    return True
```

---

## 📋 구현 체크리스트

### Week 1: 신뢰도 스택 구축
- [ ] 새로운 Google 계정 5개 생성
- [ ] NekoBox VPN 프로필 5개 설정
- [ ] `config/account_vpn_binding.json` 작성
- [ ] 5개 디바이스에서 수동 로그인 + 쿠키 저장
- [ ] `SessionManager` 클래스 구현
- [ ] 쿠키 암호화 저장 로직 구현

### Week 2: 자동화 통합
- [ ] `YouTubeAutomationWithSession` 클래스 구현
- [ ] 쿠키 주입 방식 테스트
- [ ] 5개 디바이스에서 자동화 작업 실행
- [ ] 성공률 측정 (목표: 90%+)

### Week 3-4: 확장
- [ ] 성공 검증 후 50개 계정으로 확장
- [ ] 계정 워밍업 자동화 (부분)
- [ ] 모니터링 대시보드 구축
- [ ] 실패 계정 자동 교체 시스템

---

## 🎯 성공 기준

| 지표 | 목표 |
|------|------|
| **로그인 성공률** | 90%+ (Phase 1) |
| **쿠키 유효 기간** | 7일 이상 |
| **YouTube 댓글 성공률** | 95%+ |
| **계정당 수명** | 3개월+ |

---

## ⚠️ 중요 주의사항

1. **계정 위생**: 새 계정은 절대 기술적 우회 시도 없이 깨끗하게 유지
2. **IP 일관성**: 한 계정은 항상 같은 VPN 프로필만 사용
3. **행동 자연성**: 작업 간 불규칙적인 지연, 동시 요청 금지
4. **쿨다운**: 로그인 실패 시 최소 5-10분 대기 후 재시도

---

## 📚 참고 문서

- `docs/guides/GOOGLE_LOGIN_BOT_EVASION.md`: 자연스러운 로그인 흐름
- `docs/guides/HYBRID_QUICK_START.md`: NekoBox VPN 설정
- `config/account_vpn_binding.json`: 계정-VPN 바인딩