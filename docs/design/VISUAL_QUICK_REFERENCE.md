# PhoneBoard GUI Visual Quick Reference

> **Quick Visual Guide**: Before/After comparisons for all major UI improvements

---

## Button Label Transformations

### Critical Buttons (30+ Changes)

```
BEFORE                          →  AFTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

NekoBox 배포 (Robust)           →  🌐 VPN 자동 설정
                                   Tooltip: 각 핸드폰에 인터넷 우회 설정(VPN)을
                                           자동으로 설치합니다. (30초/대)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

디스플레이 표준화               →  📱 화면 크기 통일
                                   Tooltip: 모든 디바이스의 화면 크기와
                                           글자 크기를 동일하게 맞춥니다. (15초/대)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

YouTube 데이터 초기화           →  🔄 YouTube 앱 초기화
(pm clear)                         Tooltip: YouTube 앱의 임시 데이터를 삭제합니다.
                                           (로그인 정보는 유지됩니다)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Level 2: UI Automator 방식      →  🤖 방법 2: 자동 클릭 (권장)
                                   Tooltip: 화면에 있는 버튼을 자동으로 찾아서
                                           클릭합니다. (가장 안정적, 95% 성공률)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Level 3: Fixed Coordinates      →  ⚡ 방법 3: 빠른 클릭
                                   Tooltip: 미리 정해진 위치를 바로 클릭합니다.
                                           (매우 빠름 5초, 성공률 60-70%)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Level 4: 반자동 복구            →  👤 방법 4: 함께 하는 방식
(IP는 수동)                        Tooltip: VPN 주소 입력만 직접 하시고,
                                           나머지는 자동으로 처리됩니다. (100% 성공)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

선택 디바이스 로그인            →  🔐 선택한 핸드폰만 로그인
                                   Tooltip: 체크한 디바이스에만 구글 계정으로
                                           로그인합니다. (1-2분/대)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

전체 로그인                     →  🔐 모든 핸드폰 로그인
                                   Tooltip: 연결된 모든 디바이스에 로그인합니다.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

복구 시작                       →  🔧 자동 복구 시작
                                   Tooltip: 선택한 핸드폰의 문제를 자동으로
                                           해결합니다. (1-2분)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

일시정지                        →  ⏸️ 일시정지
                                   Tooltip: 진행 중인 모든 작업을 잠시 멈춥니다.
                                           데이터는 보존됩니다.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

재시작                          →  🔄 재시작
                                   Tooltip: 선택한 디바이스를 껏다 켭니다.
                                           (약 1분, 진행 중인 작업 중단됨)
```

---

## Context Menu (Right-Click) Redesign

```
BEFORE                          →  AFTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌──────────────────────────┐   ┌──────────────────────────────────┐
│ 디바이스 상세 정보        │   │ 📊 자세히 보기                   │
│ YouTube 시작             │   │ ▶️ YouTube 시작                  │
│ YouTube 중지             │   │ ⏹️ YouTube 중지                  │
│ YouTube 데이터 초기화    │   │ 🔄 YouTube 초기화                │
│                          │   │ ─────────────────────────────── │
│ NekoBox VPN 연결         │   │ 🌐 VPN 연결                      │
│ NekoBox VPN 해제         │   │ 🌐 VPN 끊기                      │
│                          │   │ ─────────────────────────────── │
│ 복구 시작                │   │ 🔧 자동 복구 시작                │
└──────────────────────────┘   └──────────────────────────────────┘

Changes:
✅ Icons for quick recognition
✅ Shorter labels
✅ "해제" → "끊기" (more concrete)
✅ Clear visual separators
```

---

## Error Dialog Transformation

### Example 1: ADB Not Found

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BEFORE (Unhelpful)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌─────────────────────────┐
│ Error                   │
├─────────────────────────┤
│ ADB not found           │
│                         │
│ [OK]                    │
└─────────────────────────┘

Problems:
❌ No explanation
❌ No solution
❌ Technical term
❌ Dead end


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AFTER (Helpful)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌──────────────────────────────────────────────────┐
│ ⚠️ ADB 프로그램을 찾을 수 없습니다              │
├──────────────────────────────────────────────────┤
│                                                  │
│ 무엇이 문제인가요?                               │
│ 안드로이드 핸드폰을 제어하는 프로그램인         │
│ ADB가 컴퓨터에 설치되어 있지 않습니다.           │
│                                                  │
│ 어떻게 해결하나요?                               │
│                                                  │
│ ① 자동 설치 (권장)                              │
│    ADB 자동 설치 버튼을 누르세요                │
│    ⏱️ 약 1분                                    │
│                                                  │
│ ② 수동 설치                                     │
│    설치 가이드를 보고 직접 설치하세요           │
│    ⏱️ 약 5분                                    │
│                                                  │
├──────────────────────────────────────────────────┤
│ [🔧 ADB 자동 설치]  [📖 가이드]  [닫기]        │
└──────────────────────────────────────────────────┘

Improvements:
✅ Clear problem explanation
✅ Multiple solutions offered
✅ Action buttons embedded
✅ Time estimates
✅ Friendly language
```

### Example 2: Recovery Failed

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BEFORE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌─────────────────────────────────┐
│ 복구 실패                       │
├─────────────────────────────────┤
│ UI 요소를 찾을 수 없음          │
│                                 │
│ [OK]                            │
└─────────────────────────────────┘


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AFTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌──────────────────────────────────────────────────┐
│ 🔴 자동 복구에 실패했습니다                     │
├──────────────────────────────────────────────────┤
│                                                  │
│ 무엇이 문제인가요?                               │
│ 디바이스의 화면 구성이 예상과 달라               │
│ 자동으로 버튼을 찾을 수 없습니다.               │
│                                                  │
│ 어떻게 해결하나요?                               │
│                                                  │
│ ① 수동 방식 사용 (권장)                         │
│    화면을 직접 보면서 단계별로 진행             │
│    ⏱️ 2-3분                                     │
│                                                  │
│ ② 핸드폰 재시작 후 다시 시도                    │
│    ⏱️ 1분                                       │
│                                                  │
├──────────────────────────────────────────────────┤
│ [👤 수동 방식]  [🔄 재시작 후 재시도]  [닫기]  │
└──────────────────────────────────────────────────┘
```

---

## Device List Color Coding

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BEFORE (No Color Distinction)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌──────────────────────────────────────────────────────┐
│ Device-1  192.168.1.100  정상     YouTube: 로그인  │
│ Device-2  192.168.1.101  작업중   YouTube: 작업중  │
│ Device-3  192.168.1.102  오류     YouTube: 차단    │
│ Device-4  192.168.1.103  대기     YouTube: 대기    │
└──────────────────────────────────────────────────────┘

All rows look the same - hard to spot problems


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AFTER (Color-Coded with Icons)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌──────────────────────────────────────────────────────┐
│ 🟢 Device-1  192.168.1.100  정상     YouTube: 로그인│  Green
│                                                      │  Background
├──────────────────────────────────────────────────────┤
│ 🔵 Device-2  192.168.1.101  작업중   YouTube: 작업중│  Blue
│     ████████████░░░░░░░░ 60%                        │  Background
├──────────────────────────────────────────────────────┤
│ 🔴 Device-3  192.168.1.102  오류     YouTube: 차단  │  Red
│     ⚠️ 자동 복구 필요                               │  Background
├──────────────────────────────────────────────────────┤
│ ⚪ Device-4  192.168.1.103  대기     YouTube: 대기  │  Gray
│                                                      │  Background
└──────────────────────────────────────────────────────┘

Status Colors:
🟢 Green   (#E8F5E9) = Normal, everything working
🔵 Blue    (#E3F2FD) = Active, currently working
🔴 Red     (#FFEBEE) = Error, attention needed
🟡 Yellow  (#FFF9C4) = Warning, minor issue
🟠 Orange  (#FFE0B2) = Recovery in progress
⚪ Gray    (#F5F5F5) = Idle, waiting
```

---

## Visual Hierarchy: Device Panel Layout

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BEFORE (Flat, Everything Equal Weight)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌────────────────────────────────────────────────────┐
│ 전체 상태                                          │
│ 연결됨: 12  작업중: 3  대기: 9  완료: 45           │
├────────────────────────────────────────────────────┤
│ 디바이스 목록                                      │
│ [전체선택] [해제] [새로고침] [필터: 전체 ▼]       │
│                                                    │
│ ☐ Device-1  192.168.1.100  정상                   │
│ ☐ Device-2  192.168.1.101  작업중                 │
│ ☐ Device-3  192.168.1.102  오류                   │
│ ...                                                │
├────────────────────────────────────────────────────┤
│ [복구시작] [정지] [재시작] [초기화] [표준화]      │
│ [NekoBox 배포]                                     │
└────────────────────────────────────────────────────┘


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AFTER (Clear Hierarchy: Primary → Secondary → Tertiary)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ PRIMARY: Hero Section (18px bold)                   ┃
┃                                                     ┃
┃  📱 12대 연결됨    🎯 3대 선택됨                   ┃
┃  ✅ 45개 완료      ⚠️ 1대 주의 필요                ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

┌─────────────────────────────────────────────────────┐
│ SECONDARY: Main Actions (14px)                     │
│                                                     │
│  🎯 선택한 핸드폰 (3대)                            │
│                                                     │
│  ┏━━━━━━━┓  ┏━━━━━━━┓  ┏━━━━━━━┓               │
│  ┃ 🔧    ┃  ┃ ⏸️    ┃  ┃ 🔄    ┃               │
│  ┃ 자동  ┃  ┃ 일시  ┃  ┃ 재시작┃               │
│  ┃ 복구  ┃  ┃ 정지  ┃  ┃       ┃               │
│  ┗━━━━━━━┛  ┗━━━━━━━┛  ┗━━━━━━━┛               │
│   1-2분      즉시       1분                       │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ TERTIARY: Device List (12px)                       │
│                                                     │
│  모든 핸드폰 (12대)    [검색: ____] [필터 ▼]      │
│                                                     │
│  🟢 [v] 디바이스-1  | 정상 | 대기                 │
│  🔵 [v] 디바이스-2  | 작업중 | ████░░ 60%         │
│  🔴 [ ] 디바이스-3  | 오류 | 복구 필요            │
│  ...                                               │
│                                                     │
│  [▼ 더보기... (9대 숨김)]                          │
└─────────────────────────────────────────────────────┘

▸ 고급 작업 (펼치기) ◂                                   QUATERNARY
  [📱 화면 통일] [🌐 VPN 설정] [⚙️ 고급 설정]          (10px, collapsed)
```

---

## Recovery Panel: Level Selection Redesign

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BEFORE (Technical Radio Buttons)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌──────────────────────────────────────────────────┐
│ 복구 레벨 선택                                   │
├──────────────────────────────────────────────────┤
│ ( ) Level 1: Config 파일 방식 (미구현)          │
│     NekoBox 설정 파일 직접 수정                  │
│                                                  │
│ (●) Level 2: UI Automator 방식 (권장)           │
│     화면 요소를 자동으로 찾아서 처리             │
│                                                  │
│ ( ) Level 3: Fixed Coordinates                  │
│     미리 정해진 위치를 바로 클릭                 │
│                                                  │
│ ( ) Level 4: 반자동 (IP는 수동)                 │
│     IP 변경만 사용자가 직접                      │
│                                                  │
│ [복구 시작]                                      │
└──────────────────────────────────────────────────┘


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AFTER (Visual Cards with Clear Differentiation)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 어떤 방법으로 복구하시겠습니까?                  ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ RECOMMENDED (Highlighted, Larger Card)            ┃
┃                                                   ┃
┃  🤖 방법 2: 자동 클릭 방식                       ┃
┃                                                   ┃
┃  ✅ 가장 안정적 (95% 성공률)                     ┃
┃  ⏱️ 빠름 (30초)                                  ┃
┃  💡 처음 사용자에게 권장                         ┃
┃                                                   ┃
┃  작동 원리:                                       ┃
┃  화면의 버튼을 자동으로 찾아서 클릭합니다.       ┃
┃  화면이 바뀌어도 작동합니다.                     ┃
┃                                                   ┃
┃  [◉ 이 방법 선택]                                ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

┌──────────────────────┐  ┌──────────────────────┐
│ ⚡ 방법 3: 빠른 클릭 │  │ 👤 방법 4: 함께하기  │
│                      │  │                      │
│ 매우 빠름 (5초)      │  │ 100% 성공 보장       │
│ 성공률 60-70%        │  │ 시간 오래 걸림       │
│                      │  │ (2분/대)             │
│ [  선택  ]           │  │ [  선택  ]           │
└──────────────────────┘  └──────────────────────┘

                 ┏━━━━━━━━━━━━━━━━━━┓
                 ┃ 🔧 복구 시작     ┃ CALL-TO-ACTION
                 ┃                  ┃ (Large, Blue)
                 ┃ (3대 선택됨)     ┃
                 ┗━━━━━━━━━━━━━━━━━━┛
```

---

## Progress Indicator Redesign

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BEFORE (Plain Progress Bar)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Device-1  ████████████░░░░░░░░ 60%


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AFTER (Detailed Progress with Stage Info)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌──────────────────────────────────────────────────────┐
│ 🔵 디바이스-1                                        │
│                                                      │
│ 진행 단계: 2/4                                       │
│ ████████████████████░░░░░░░░░░░░░░░░ 60%           │
│                                                      │
│ 현재 작업: VPN 연결 중...                           │
│ 예상 남은 시간: 약 30초                             │
│                                                      │
│ ✅ 1단계: NekoBox 앱 실행 완료                      │
│ 🔵 2단계: VPN 프로필 선택 중... (현재)              │
│ ⏳ 3단계: VPN 연결 대기중                           │
│ ⏳ 4단계: YouTube 확인 대기중                       │
└──────────────────────────────────────────────────────┘

Color-coded stages:
✅ Green = Completed
🔵 Blue = Current
⏳ Gray = Waiting
```

---

## Icon Library Reference

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ACTION ICONS (What happens)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔧  Fix/Repair       → Recovery, troubleshooting
▶️  Start/Play       → Begin tasks, start services
⏸️  Pause           → Temporary stop
⏹️  Stop            → Complete stop
🔄  Refresh/Restart  → Reload, reboot
✅  Confirm/Done     → Success, completed
❌  Cancel/Error     → Stop, error state
➕  Add             → Create new item
➖  Remove          → Delete item
🔗  Connect/Link    → Associate, attach
🔍  Search          → Find, discover


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STATUS ICONS (Current state)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🟢  Normal           → Everything working
🔵  Active           → Currently working
🟡  Warning          → Attention needed
🔴  Error            → Problem occurred
⚪  Idle            → Waiting
🟠  Recovery         → Being fixed


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FEATURE ICONS (What it is)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📱  Device           → Phone, tablet
🌐  Network          → VPN, proxy, internet
🔐  Security         → Login, authentication
📊  Data             → Stats, reports, analytics
⚙️  Settings         → Configuration
📝  Logs             → Activity records
🎯  Target           → Selected items
🤖  Automation       → Automatic processes
👤  User/Manual      → Human action needed
⚡  Fast             → Quick operations
📖  Documentation    → Help, guides
🎓  Tutorial         → Learning, education
```

---

## Button States Visual Guide

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Button State Visualization
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ENABLED (Default State)
┌───────────────────────┐
│  🔧 자동 복구 시작    │  Background: #2196F3 (Blue)
└───────────────────────┘  Text: White
                           Shadow: 2px 2px 4px rgba(0,0,0,0.2)
                           Cursor: Hand


HOVERED (Mouse Over)
┏━━━━━━━━━━━━━━━━━━━━━━━┓
┃  🔧 자동 복구 시작    ┃  Background: #1976D2 (Darker Blue)
┗━━━━━━━━━━━━━━━━━━━━━━━┛  Text: White
                           Shadow: 3px 3px 6px rgba(0,0,0,0.3)
                           Transform: scale(1.02) - subtle grow
                           Cursor: Hand


PRESSED (Click Down)
╔═══════════════════════╗
║  🔧 자동 복구 시작    ║  Background: #0D47A1 (Darkest Blue)
╚═══════════════════════╝  Text: White
                           Shadow: 1px 1px 2px rgba(0,0,0,0.2)
                           Transform: scale(0.98) - subtle shrink


DISABLED (Not Available)
┌ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─┐
│  🔧 자동 복구 시작    │  Background: #F5F5F5 (Gray)
└ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─┘  Text: #9E9E9E (Light Gray)
                           Shadow: None
                           Opacity: 0.5
                           Cursor: Not-allowed
```

---

## Typography Scale Examples

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Typography Hierarchy
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

HERO (18px bold #212121)
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 📱 12대 연결됨                                    ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

HEADING (14px bold #424242)
┌──────────────────────────────────────────────────┐
│ 🎯 선택한 핸드폰 (3대)                           │
└──────────────────────────────────────────────────┘

SUBHEADING (12px normal #616161)
  빠른 작업

BODY (10px normal #757575)
  이 버튼은 선택한 디바이스의 문제를 자동으로
  해결합니다. 예상 시간은 1-2분입니다.

CAPTION (9px normal #9E9E9E)
  마지막 업데이트: 2분 전
```

---

## Spacing Examples

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Spacing Hierarchy
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SECTION (32px)
┏━━━━━━━━━━━━━━━━━━━━┓
┃ Primary Section    ┃
┗━━━━━━━━━━━━━━━━━━━━┛
        32px ↓
┌────────────────────┐
│ Secondary Section  │
└────────────────────┘


SUBSECTION (24px)
┌────────────────────┐
│ Subsection A       │
└────────────────────┘
        24px ↓
┌────────────────────┐
│ Subsection B       │
└────────────────────┘


GROUP (16px)
[Button 1]
   16px ↓
[Button 2]


ITEM (8px)
Label: 8px → [Input Field]


TIGHT (4px)
Icon 4px → Text
```

---

## First-Run Wizard Screens

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Screen 1: Welcome
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                                                   ┃
┃              👋 환영합니다!                       ┃
┃                                                   ┃
┃         PhoneBoard에 오신 것을                    ┃
┃            환영합니다                             ┃
┃                                                   ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

        ┌──────────────────────────┐
        │   [  📱  ]               │
        │   16대의 안드로이드       │
        │   핸드폰을 한번에         │
        │   제어할 수 있습니다      │
        └──────────────────────────┘

         ┌─────────────────────────┐
         │   [  🤖  ]              │
         │   자동으로 YouTube       │
         │   댓글과 답글을          │
         │   작성합니다             │
         └─────────────────────────┘

          ┌────────────────────────┐
          │   [  ⚡  ]             │
          │   5분만 배우면          │
          │   바로 사용 가능합니다  │
          └────────────────────────┘

           ●━━━━○━━━━○━━━━○━━━━○
           1   2   3   4   5

         [▶ 5분 튜토리얼 시작]   [나중에]


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Screen 2: System Check
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃  1단계: 시스템 확인                               ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

자동으로 필요한 프로그램을 확인하고 있습니다...

┌─────────────────────────────────────────────────┐
│                                                 │
│  ✅ ADB 프로그램 찾음                           │
│     → C:\Program Files\Laixi\adb.exe            │
│                                                 │
│  🔍 USB 드라이버 확인 중...                     │
│     ████████░░░░░░░░░░░░░░ 40%                 │
│                                                 │
│  ⏳ 인터넷 연결 확인 대기 중...                  │
│                                                 │
└─────────────────────────────────────────────────┘

           ●━━━━●━━━━○━━━━○━━━━○
           1   2   3   4   5

                [잠시만 기다려주세요...]


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Screen 5: Completion
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                                                   ┃
┃              🎉 축하합니다!                       ┃
┃                                                   ┃
┃          이제 PhoneBoard를                        ┃
┃          사용할 준비가 되었습니다!                ┃
┃                                                   ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

        ┌──────────────────────────┐
        │  ✅ 시스템 확인 완료      │
        │  ✅ 12대 핸드폰 연결      │
        │  ✅ VPN 설정 완료         │
        └──────────────────────────┘

         다음에 무엇을 해야 하나요?

         ┌─────────────────────────┐
         │  📖 사용 설명서 보기    │
         └─────────────────────────┘

         ┌─────────────────────────┐
         │  🎬 비디오 튜토리얼     │
         └─────────────────────────┘

         ┌─────────────────────────┐
         │  🚀 바로 시작하기       │
         └─────────────────────────┘

           ●━━━━●━━━━●━━━━●━━━━●
           완료!

        [□ 다음에 이 화면 보지 않기]

              [시작하기 ▶]
```

---

## Implementation Priority Checklist

### Sprint 1 (Week 1): Foundation
```
□ EnhancedTooltip component
□ Tooltip for all device panel buttons (6)
□ Tooltip for all recovery panel options (5)
□ Tooltip for YouTube login buttons (4)
□ FriendlyErrorDialog component
□ Error template: ADB not found
□ Error template: No devices
□ Error template: Recovery failed
```

### Sprint 2 (Week 2): Visual Identity
```
□ Icon integration in all buttons
□ Context menu redesign
□ Device list color coding
□ Button state styling (hover/pressed/disabled)
□ Visual hierarchy: Device panel
□ Visual hierarchy: Recovery panel
```

### Sprint 3 (Week 3): User Journey
```
□ Color system implementation
□ Progress indicator redesign
□ First-run wizard framework
□ Wizard: Welcome screen
□ Wizard: System check screen
□ Wizard: Completion screen
```

### Sprint 4 (Week 4): Polish
```
□ Typography scale consistency
□ Spacing scale consistency
□ Accessibility improvements
□ User testing with 5+ non-technical users
□ Bug fixes and refinements
```

---

## Quick Testing Guide

### Usability Test Script

**Test Participant Profile:**
- No programming experience
- Never used PhoneBoard before
- Comfortable with smartphones and basic computer use

**Test Tasks:**
1. Find and press the button to check connected phones
2. Select 3 devices and start automatic recovery
3. Add a Google account
4. Interpret what a red device status means

**Success Criteria:**
- 80%+ task completion rate without help
- Average task time < 2 minutes
- 8/10+ satisfaction score
- Zero "I don't know what this means" statements

---

## Key Takeaways

### Before State Problems
❌ Technical jargon everywhere
❌ No guidance on what buttons do
❌ Errors are dead ends
❌ Everything looks equally important
❌ Steep learning curve

### After State Solutions
✅ Plain language labels
✅ Helpful tooltips on everything
✅ Errors offer solutions
✅ Clear visual hierarchy
✅ 5-minute onboarding

### Design Principles Applied
1. **Speak Naturally**: Grandma-friendly language
2. **Show, Don't Tell**: Icons + visual cues
3. **Always Guide**: Never leave users stuck
4. **Prioritize Ruthlessly**: Most important = biggest
5. **Build Confidence**: Small wins lead to mastery

---

**Document Version**: 1.0
**Last Updated**: 2025-11-04
**For**: PhoneBoard Visual Design Implementation
**Status**: Ready for Development