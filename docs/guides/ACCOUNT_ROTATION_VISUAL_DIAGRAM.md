# Google Login Account Rotation - Visual Diagrams

## 🎯 Complete Workflow with Account Rotation

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                         GOOGLE LOGIN WITH RETRY                               │
│                     (Account Rotation on 2FA Detection)                       │
└──────────────────────────────────────────────────────────────────────────────┘

START: Device needs Google login
         |
         v
    ┌─────────────────────────────────────┐
    │   Check Available Accounts          │
    │   (AccountManager.get_available())  │
    └─────────────────────────────────────┘
         |
         |---> No accounts available?
         |           |
         |           v
         |     ┌──────────────────────────┐
         |     │  ERROR: Pool Exhausted   │
         |     │  "All accounts have 2FA  │
         |     │   or are in use"         │
         |     └──────────────────────────┘
         |                |
         |                v
         |              FAIL ❌
         |
         v
    ┌─────────────────────────────────────┐
    │  Lock Account A for Device/Thread   │
    │  - Set status: IN_USE               │
    │  - Set locked_by_thread             │
    │  - Set locked_at: now               │
    └─────────────────────────────────────┘
         |
         v
    ┌─────────────────────────────────────┐
    │  Attempt Login: Account A           │
    │  (NaturalGoogleLogin.execute())     │
    └─────────────────────────────────────┘
         |
         |
    ┌────┴─────┬──────────────┬────────────────┐
    |          |              |                |
    v          v              v                v
┌────────┐  ┌──────┐    ┌──────────┐   ┌─────────────┐
│SUCCESS │  │ 2FA  │    │  OTHER   │   │   NETWORK   │
│  ✅    │  │  🔐  │    │  FAILURE │   │   ERROR     │
└────────┘  └──────┘    └──────────┘   └─────────────┘
    |          |              |                |
    |          |              |                |
    v          v              v                v
┌────────────────────────────────────────────────────┐
│              RESULT HANDLING                       │
└────────────────────────────────────────────────────┘
    |          |              |                |
    |          |              |                |
    v          v              v                v

┌──────────────────────────────────────────────────────────────┐
│ CASE 1: SUCCESS ✅                                           │
├──────────────────────────────────────────────────────────────┤
│ 1. Release lock (clear locked_by_thread)                     │
│ 2. Keep status: IN_USE                                       │
│ 3. Keep assigned_device: current device                      │
│ 4. Save to JSON                                              │
│ 5. Navigate to YouTube                                       │
│ 6. DONE ✅                                                   │
└──────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│ CASE 2: 2FA DETECTED 🔐                                      │
├──────────────────────────────────────────────────────────────┤
│ 1. Blacklist Account A:                                      │
│    - status = TWO_FA_DETECTED                                │
│    - blacklisted_reason = "2FA_SMS_CODE"                     │
│    - blacklisted_at = now                                    │
│    - Clear locked_by_thread                                  │
│    - Clear assigned_device                                   │
│ 2. Save to blacklist_history in JSON                         │
│ 3. Reset Device (~20 seconds):                               │
│    - YouTubeQuickReset.reset_youtube()                       │
│    - Clear app data                                          │
│    - Clear Google accounts                                   │
│ 4. Get DIFFERENT Account B from pool                         │
│ 5. Lock Account B                                            │
│ 6. Retry login with Account B                                │
│ 7. Loop back to "Attempt Login"                              │
└──────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│ CASE 3: OTHER FAILURE ⚠️                                     │
├──────────────────────────────────────────────────────────────┤
│ 1. Release Account A:                                        │
│    - status = AVAILABLE                                      │
│    - login_attempts += 1                                     │
│    - Clear locked_by_thread                                  │
│    - Clear assigned_device                                   │
│ 2. Save to JSON                                              │
│ 3. Retry logic:                                              │
│    - If attempts < max: Get DIFFERENT Account B              │
│    - Else: FAIL with error                                   │
└──────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│ CASE 4: MAX ATTEMPTS REACHED 🚫                              │
├──────────────────────────────────────────────────────────────┤
│ 1. Release current account                                   │
│ 2. Return LoginResult:                                       │
│    - success = False                                         │
│    - error_message = "Max attempts (3) reached"              │
│    - attempts_made = 3                                       │
│    - accounts_tried = [A, B, C]                              │
│    - total_time = elapsed                                    │
│ 3. FAIL ❌                                                   │
└──────────────────────────────────────────────────────────────┘
```

---

## 🔄 Account Pool State Transitions

```
┌──────────────────────────────────────────────────────────────────┐
│                    ACCOUNT STATUS LIFECYCLE                       │
└──────────────────────────────────────────────────────────────────┘

     ┌─────────────┐
     │  AVAILABLE  │ ◄────────────────────────────────┐
     └─────────────┘                                  │
            │                                         │
            │ get_next_available_account()            │
            │                                         │
            v                                         │
     ┌─────────────┐                                  │
     │   IN_USE    │                                  │
     │  (locked)   │                                  │
     └─────────────┘                                  │
            │                                         │
            │                                         │
       ┌────┴────┬────────────────┐                  │
       │         │                │                  │
       v         v                v                  │
   SUCCESS    2FA ❌         FAILURE               │
       │         │                │                  │
       v         v                v                  │
  ┌─────────────────┐  ┌──────────────────┐  release_account()
  │     IN_USE      │  │ TWO_FA_DETECTED  │         │
  │  (keep locked)  │  │  (blacklisted)   │         │
  └─────────────────┘  └──────────────────┘         │
       │                       │                     │
       │                       │                     │
       │                unblacklist_account()        │
       │                       │                     │
       │                       └─────────────────────┘
       │
   (Device keeps
    this account
    assigned)
```

---

## 🧵 Thread Safety Mechanism

```
┌──────────────────────────────────────────────────────────────────┐
│               CONCURRENT DEVICE OPERATIONS                        │
└──────────────────────────────────────────────────────────────────┘

Device 1 Thread          Device 2 Thread          Device 3 Thread
     │                        │                        │
     │                        │                        │
     v                        v                        v
┌─────────────────────────────────────────────────────────────┐
│          AccountManager with threading.Lock()               │
│  ┌───────────────────────────────────────────────────┐     │
│  │ get_next_available_account()                      │     │
│  │  1. Acquire lock                                  │     │
│  │  2. Cleanup stale locks                           │     │
│  │  3. Find available accounts                       │     │
│  │  4. Sort by usage                                 │     │
│  │  5. Lock first account                            │     │
│  │  6. Release lock                                  │     │
│  │  7. Return account                                │     │
│  └───────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
     │                        │                        │
     v                        v                        v
┌──────────┐            ┌──────────┐            ┌──────────┐
│Account A │            │Account B │            │Account C │
│ Locked   │            │ Locked   │            │ Locked   │
└──────────┘            └──────────┘            └──────────┘

RESULT: Each device gets UNIQUE account (no collision)
```

---

## 📊 Account Pool Management

```
┌──────────────────────────────────────────────────────────────────┐
│                    ACCOUNT POOL OVERVIEW                          │
└──────────────────────────────────────────────────────────────────┘

Initial State (5 accounts):
┌─────────────────────────────────────────────────────────────────┐
│ Account A: AVAILABLE  │ login_attempts: 0  │ locked: No        │
│ Account B: AVAILABLE  │ login_attempts: 0  │ locked: No        │
│ Account C: AVAILABLE  │ login_attempts: 0  │ locked: No        │
│ Account D: AVAILABLE  │ login_attempts: 0  │ locked: No        │
│ Account E: AVAILABLE  │ login_attempts: 1  │ locked: No        │
└─────────────────────────────────────────────────────────────────┘
Available: 5 | In Use: 0 | Blacklisted: 0


After Device 1 login attempt (Account A - 2FA detected):
┌─────────────────────────────────────────────────────────────────┐
│ Account A: 2FA_DETECTED  │ blacklisted: "2FA_SMS_CODE"         │
│ Account B: AVAILABLE     │ login_attempts: 0  │ locked: No     │
│ Account C: AVAILABLE     │ login_attempts: 0  │ locked: No     │
│ Account D: AVAILABLE     │ login_attempts: 0  │ locked: No     │
│ Account E: AVAILABLE     │ login_attempts: 1  │ locked: No     │
└─────────────────────────────────────────────────────────────────┘
Available: 4 | In Use: 0 | Blacklisted: 1


After Device 1 retry (Account B - success):
┌─────────────────────────────────────────────────────────────────┐
│ Account A: 2FA_DETECTED  │ blacklisted: "2FA_SMS_CODE"         │
│ Account B: IN_USE        │ assigned: Device1  │ locked: No     │
│ Account C: AVAILABLE     │ login_attempts: 0  │ locked: No     │
│ Account D: AVAILABLE     │ login_attempts: 0  │ locked: No     │
│ Account E: AVAILABLE     │ login_attempts: 1  │ locked: No     │
└─────────────────────────────────────────────────────────────────┘
Available: 3 | In Use: 1 | Blacklisted: 1


After 3 concurrent devices login:
┌─────────────────────────────────────────────────────────────────┐
│ Account A: 2FA_DETECTED  │ blacklisted: "2FA_SMS_CODE"         │
│ Account B: IN_USE        │ assigned: Device1  │ locked: No     │
│ Account C: IN_USE        │ assigned: Device2  │ locked: No     │
│ Account D: IN_USE        │ assigned: Device3  │ locked: No     │
│ Account E: AVAILABLE     │ login_attempts: 1  │ locked: No     │
└─────────────────────────────────────────────────────────────────┘
Available: 1 | In Use: 3 | Blacklisted: 1
```

---

## ⏱️ Timing Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│              LOGIN WORKFLOW TIMELINE                              │
└──────────────────────────────────────────────────────────────────┘

Time    Action                              Duration    Cumulative
────────────────────────────────────────────────────────────────────
0s      Get Account A from pool             < 0.05s     0.05s
0.05s   Lock Account A                      < 0.01s     0.06s
0.06s   Attempt login (Account A)           30-60s      60s
60s     ❌ 2FA detected                     1s          61s
61s     Blacklist Account A                 0.5s        61.5s
61.5s   Reset device                        20s         81.5s
81.5s   Get Account B from pool             < 0.05s     81.55s
81.55s  Lock Account B                      < 0.01s     81.56s
81.56s  Attempt login (Account B)           30-60s      141s
141s    ✅ Success!                         1s          142s
142s    Release lock (keep IN_USE)          0.5s        142.5s
────────────────────────────────────────────────────────────────────
TOTAL: ~2.4 minutes (2FA detected once, retry succeeded)
```

---

## 🎛️ Configuration Flow

```
┌──────────────────────────────────────────────────────────────────┐
│           CONFIGURATION & INITIALIZATION                          │
└──────────────────────────────────────────────────────────────────┘

1. Load Accounts:
   config/google_accounts.json
         │
         v
   AccountManager._load_from_file()
         │
         v
   Parse accounts with status fields
         │
         v
   Store in: List[GoogleAccount]


2. Initialize Orchestrator:
   AccountManager
         │
         v
   GoogleLoginRetryOrchestrator(
       account_manager,
       max_attempts=3,
       reset_on_2fa=True
   )


3. Execute Login:
   orchestrator.login_with_auto_retry(device_id)
         │
         ├──> Attempt 1: Account A
         │         │
         │         ├──> 2FA? → Blacklist → Reset
         │         │
         │    Attempt 2: Account B
         │         │
         │         ├──> Success? → Done ✅
         │         │
         │    Attempt 3: Account C
         │         │
         │         └──> Max attempts → Fail ❌
         │
         v
   Return LoginResult
```

---

## 📈 Success Path vs Failure Paths

```
┌──────────────────────────────────────────────────────────────────┐
│                    EXECUTION PATHS                                │
└──────────────────────────────────────────────────────────────────┘

PATH 1: Immediate Success (BEST CASE)
───────────────────────────────────────────────────────
Get Account A → Login → SUCCESS ✅
Time: ~60 seconds
Accounts used: 1


PATH 2: 2FA on First, Success on Second (COMMON CASE)
───────────────────────────────────────────────────────
Get Account A → Login → 2FA ❌ → Blacklist → Reset → 
Get Account B → Login → SUCCESS ✅
Time: ~140 seconds
Accounts used: 2


PATH 3: Multiple Failures, Final Success (WORST SUCCESS)
───────────────────────────────────────────────────────
Get Account A → Login → 2FA ❌ → Blacklist → Reset →
Get Account B → Login → FAIL ❌ → Release → 
Get Account C → Login → SUCCESS ✅
Time: ~180 seconds
Accounts used: 3


PATH 4: All Attempts Failed (FAILURE)
───────────────────────────────────────────────────────
Get Account A → Login → 2FA ❌ → Blacklist → Reset →
Get Account B → Login → 2FA ❌ → Blacklist → Reset →
Get Account C → Login → FAIL ❌ → 
FAIL (Max attempts) 🚫
Time: ~180 seconds
Accounts used: 3
```

---

**Full Documentation**: See [GOOGLE_LOGIN_RETRY_WORKFLOW_PLAN.md](./GOOGLE_LOGIN_RETRY_WORKFLOW_PLAN.md)
