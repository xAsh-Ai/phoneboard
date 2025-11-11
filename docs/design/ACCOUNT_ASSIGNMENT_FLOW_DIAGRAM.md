# Account Assignment Flow Diagrams

**Visual reference for account pool integration architecture**

---

## 1. Current System (Before Integration)

```
┌─────────────────────────────────────────────────────────────────┐
│                     DISCONNECTED SYSTEMS                         │
└─────────────────────────────────────────────────────────────────┘

INPUT CSV                    ACCOUNT POOL (UNUSED)
┌──────────────────┐        ┌──────────────────────┐
│ videoUrl         │        │ google_accounts.json │
│ accountId: "a1"  │   ✗    │ - user1@gmail.com    │
│ comment: "..."   │   ✗    │ - user2@gmail.com    │
└────────┬─────────┘   ✗    │ - user3@gmail.com    │
         │                  └──────────────────────┘
         ▼
┌──────────────────┐
│  TaskBatcher     │
│  Groups by "a1"  │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ InMemoryTaskAPI  │
│ Queues per device│
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  DeviceAgent     │
│  task.account_id │  ← STRING "a1" (useless for login!)
│  = "a1"          │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Executor        │
│  ❌ Cannot login │  ← No real credentials!
│  with "a1"       │
└──────────────────┘
```

**Problem:** CSV `accountId` is just a grouping key, not real credentials!

---

## 2. New System (After Integration)

```
┌─────────────────────────────────────────────────────────────────┐
│                     INTEGRATED SYSTEM                            │
└─────────────────────────────────────────────────────────────────┘

INPUT CSV                    ACCOUNT POOL (ACTIVE)
┌──────────────────┐        ┌──────────────────────────────┐
│ videoUrl         │        │ AccountManager               │
│ accountId: "a1"  │        │ - Thread-safe rotation       │
│ comment: "..."   │        │ - Blacklist management       │
└────────┬─────────┘        │ - Lock/unlock accounts       │
         │                  └──────────┬───────────────────┘
         ▼                             │
┌──────────────────┐                  │
│  TaskBatcher     │                  │
│  Groups by "a1"  │                  │
└────────┬─────────┘                  │
         │                             │
         ▼                             │
┌──────────────────┐                  │
│ InMemoryTaskAPI  │                  │
│ Queues per device│                  │
└────────┬─────────┘                  │
         │                             │
         ▼                             │
┌──────────────────────────────────┐  │
│  DeviceAgent                     │  │
│  1. Get task from queue          │  │
│  2. Assign account (NEW!)        ├──┘
│  3. Execute with real credentials│
│  4. Release account (NEW!)       │
└────────┬─────────────────────────┘
         │
         ▼
┌──────────────────────────────────┐
│  AccountAssignmentManager (NEW)  │
│  - Strategy: round-robin         │
│  - Exhaustion: queue/reject      │
│  - Monitoring: real-time metrics │
└────────┬─────────────────────────┘
         │
         ▼
┌──────────────────┐
│  Executor        │
│  ✅ Login with   │  ← Real GoogleAccount!
│  user1@gmail.com │
└──────────────────┘
```

**Solution:** AccountAssignmentManager bridges CSV accountId to real credentials!

---

## 3. DeviceAgent Execution Flow (Detailed)

```
┌─────────────────────────────────────────────────────────────────┐
│                    DeviceAgent.run_once()                        │
└─────────────────────────────────────────────────────────────────┘

START
  │
  ▼
┌─────────────────────────┐
│ 1. Get next task        │
│    task = api.get_next()│
└──────────┬──────────────┘
           │
           ▼
    ┌──────────────┐
    │ Task empty?  │──YES──▶ Return False
    └──────┬───────┘
           NO
           │
           ▼
┌──────────────────────────────────────┐
│ 2. Assign Account (NEW!)             │
│    account = assigner.assign_account(│
│        task=task,                    │
│        device_id=self.device_id      │
│    )                                 │
└──────────┬───────────────────────────┘
           │
           ▼
    ┌──────────────┐
    │ Account null?│──YES──▶┌──────────────────────┐
    └──────┬───────┘         │ Pool Exhausted!      │
           NO                │ - Log error          │
           │                 │ - Post failure result│
           ▼                 │ - Return False       │
┌──────────────────────────┐└──────────────────────┘
│ 3. Store account in task │
│    task.payload[          │
│      '_assigned_account'  │
│    ] = account            │
└──────────┬───────────────┘
           │
           ▼
┌──────────────────────────┐
│ 4. Apply VPN             │
│    net.apply_vpn()       │
└──────────┬───────────────┘
           │
           ▼
┌──────────────────────────┐
│ 5. Enforce cooldown      │
│    net.enforce_cooldown( │
│      account.email       │  ← Use real email!
│    )                     │
└──────────┬───────────────┘
           │
           ▼
┌──────────────────────────┐
│ 6. Retry Loop            │
│    attempt = 0           │
│    while True:           │
│      attempt += 1        │
│      result = _execute(  │
│          task, account   │  ← Pass account!
│      )                   │
│      if success or fatal │
│         or max_attempts: │
│           break          │
│      sleep(backoff)      │
└──────────┬───────────────┘
           │
           ▼
┌──────────────────────────┐
│ 7. Post result           │
│    api.post_finish()     │
└──────────┬───────────────┘
           │
           ▼
┌──────────────────────────────────────┐
│ 8. Release Account (NEW!)            │
│    (ALWAYS in finally block)         │
│    assigner.release_account(         │
│      task_id=task.id,                │
│      result=result                   │
│    )                                 │
│                                      │
│    If result.fatal and "2FA":        │
│      ▶ Blacklist account             │
│    Else:                             │
│      ▶ Mark available                │
└──────────┬───────────────────────────┘
           │
           ▼
         DONE
```

**Key Changes:**
- Step 2: **NEW** - Assign account from pool
- Step 3: **NEW** - Store account in task context
- Step 5: **CHANGED** - Use `account.email` instead of CSV `accountId`
- Step 6: **CHANGED** - Pass `account` to executors
- Step 8: **NEW** - Always release account (even on error)

---

## 4. AccountAssignmentManager Internal Flow

```
┌─────────────────────────────────────────────────────────────────┐
│            AccountAssignmentManager.assign_account()             │
└─────────────────────────────────────────────────────────────────┘

START (task, device_id)
  │
  ▼
┌─────────────────────────┐
│ 1. Acquire Lock         │
│    with self._lock:     │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│ 2. Cleanup stale locks  │
│    (unlock accounts     │
│     locked >5 mins)     │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│ 3. Get pool metrics     │
│    metrics = _get_pool_ │
│      metrics_unsafe()   │
└──────────┬──────────────┘
           │
           ▼
    ┌──────────────────┐
    │ Pool low?        │──YES──▶┌───────────────────┐
    │ (<20% available) │         │ Send low pool     │
    └──────┬───────────┘         │ alert (once)      │
           NO                    └───────────────────┘
           │
           ▼
┌─────────────────────────────────┐
│ 4. Get account by strategy      │
│    account = _get_account_by_   │
│      strategy(task, device_id)  │
│                                  │
│    Strategies:                  │
│    ├─ DIRECT_MAPPING            │
│    │  └─ Match CSV accountId    │
│    │     to account email       │
│    │                            │
│    ├─ ROUND_ROBIN               │
│    │  └─ Next available account │
│    │                            │
│    ├─ DEVICE_AFFINITY           │
│    │  └─ Prefer same account    │
│    │     per device             │
│    │                            │
│    └─ LEAST_USED                │
│       └─ Account with lowest    │
│          usage count            │
└──────────┬──────────────────────┘
           │
           ▼
    ┌──────────────┐
    │ Account NULL?│──YES──▶┌──────────────────────────┐
    └──────┬───────┘         │ 5. Handle Pool Exhaustion│
           NO                │                          │
           │                 │ Policy: QUEUE            │
           ▼                 │   ▶ Add task to queue   │
┌─────────────────────────┐ │   ▶ Return None         │
│ 6. Lock account         │ │                          │
│    account.status =     │ │ Policy: REJECT           │
│      "in_use"           │ │   ▶ Log error           │
│    account.locked_by_   │ │   ▶ Return None         │
│      thread = thread_id │ │                          │
│    account.lock_        │ │ Policy: WAIT             │
│      timestamp = now()  │ │   ▶ Release lock        │
└──────────┬──────────────┘ │   ▶ Sleep timeout       │
           │                 │   ▶ Retry               │
           ▼                 │                          │
┌─────────────────────────┐ │ Policy: ALERT            │
│ 7. Record assignment    │ │   ▶ Send alert          │
│    _assignments[task.id]│ │   ▶ Add to queue        │
│      = account          │ └──────────────────────────┘
│    _usage_counts[email] │
│      += 1               │
│    _history.append(...)  │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│ 8. Save to disk         │
│    account_manager.     │
│      save_accounts()    │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│ 9. Release Lock         │
│    (exit with block)    │
└──────────┬──────────────┘
           │
           ▼
       Return account
```

**Thread Safety:**
- Single `threading.Lock` protects all shared state
- Lock held for entire assignment process (<10ms typical)
- Stale lock cleanup prevents deadlocks

---

## 5. Assignment Strategy Comparison

```
┌─────────────────────────────────────────────────────────────────┐
│                      STRATEGY COMPARISON                         │
└─────────────────────────────────────────────────────────────────┘

STRATEGY 1: DIRECT_MAPPING
─────────────────────────────────────────────────────────────────
CSV Input:
  accountId: "account_1"  OR  "user1@gmail.com"

Mapping:
  account_1 ───▶ google_accounts.json[0] (user1@gmail.com)
  account_2 ───▶ google_accounts.json[1] (user2@gmail.com)
  user1@gmail.com ───▶ Exact email match

Use Case:
  - Controlled campaigns (specific accounts per channel)
  - Account performance tracking
  - Compliance requirements

Pros:
  ✅ Predictable account usage
  ✅ Easy debugging (know which account per task)
  ✅ Account-specific metrics

Cons:
  ❌ Requires CSV-to-account mapping configuration
  ❌ Less flexible (can't auto-balance load)


STRATEGY 2: ROUND_ROBIN (Recommended for 16 devices)
─────────────────────────────────────────────────────────────────
CSV Input:
  accountId: "any_value" (ignored)

Assignment:
  Task 1 ───▶ Account 1
  Task 2 ───▶ Account 2
  Task 3 ───▶ Account 3
  Task 4 ───▶ Account 1 (cycle)

Use Case:
  - Balanced load distribution
  - Simple setup (no mapping needed)
  - High throughput scenarios

Pros:
  ✅ Automatic load balancing
  ✅ No configuration required
  ✅ Maximizes throughput

Cons:
  ❌ No account predictability
  ❌ Can't track which account per campaign


STRATEGY 3: DEVICE_AFFINITY
─────────────────────────────────────────────────────────────────
CSV Input:
  accountId: "any_value" (ignored)

Assignment:
  Device A ───▶ Account 1 (sticky)
  Device B ───▶ Account 2 (sticky)
  Device C ───▶ Account 3 (sticky)

Use Case:
  - Device-account pairing for YouTube
  - Reduce login frequency (same account per device)
  - Device fingerprinting evasion

Pros:
  ✅ Reduces login frequency
  ✅ Better for YouTube detection evasion
  ✅ Simpler device-account relationship

Cons:
  ❌ Uneven load if devices have different task counts
  ❌ Account exhaustion if more devices than accounts


STRATEGY 4: LEAST_USED
─────────────────────────────────────────────────────────────────
CSV Input:
  accountId: "any_value" (ignored)

Assignment:
  Task 1 ───▶ Account with lowest usage count
  Task 2 ───▶ Account with lowest usage count
  ...

Use Case:
  - Account health maintenance
  - Avoid rate limiting per account
  - Maximize account lifespan

Pros:
  ✅ Balances account usage over time
  ✅ Reduces per-account rate limiting risk
  ✅ Extends account lifespan

Cons:
  ❌ Higher computational overhead (count tracking)
  ❌ Less predictable for debugging
```

---

## 6. Pool Exhaustion Scenarios

```
┌─────────────────────────────────────────────────────────────────┐
│                  POOL EXHAUSTION HANDLING                        │
└─────────────────────────────────────────────────────────────────┘

SCENARIO: All 3 accounts in use, 4th device requests account
─────────────────────────────────────────────────────────────────

           ┌──────────┐ ┌──────────┐ ┌──────────┐
           │ Account 1│ │ Account 2│ │ Account 3│
           │ IN_USE   │ │ IN_USE   │ │ IN_USE   │
           │ Device A │ │ Device B │ │ Device C │
           └──────────┘ └──────────┘ └──────────┘
                 ▲            ▲            ▲
                 │            │            │
           ┌─────┴────────────┴────────────┴─────┐
           │    AccountManager (Pool Empty)      │
           └─────────────────┬───────────────────┘
                             │
                             ▼
                    Device D requests
                    account for Task 4
                             │
              ┌──────────────┼──────────────┐
              │              │              │
              ▼              ▼              ▼
    ┌──────────────┐ ┌─────────────┐ ┌───────────┐
    │ Policy:      │ │ Policy:     │ │ Policy:   │
    │ QUEUE        │ │ REJECT      │ │ WAIT      │
    └──────┬───────┘ └──────┬──────┘ └─────┬─────┘
           │                │               │
           ▼                ▼               ▼
    ┌──────────────┐ ┌─────────────┐ ┌───────────┐
    │ Add Task 4   │ │ Return None │ │ Sleep 60s │
    │ to queue     │ │ immediately │ │ then retry│
    │              │ │             │ │           │
    │ Wait for     │ │ DeviceAgent │ │ Block     │
    │ account      │ │ logs error  │ │ thread    │
    │ release      │ │             │ │           │
    └──────┬───────┘ └──────┬──────┘ └─────┬─────┘
           │                │               │
           ▼                ▼               ▼
    ┌──────────────┐ ┌─────────────┐ ┌───────────┐
    │ Device A     │ │ Task marked │ │ Retry     │
    │ releases     │ │ as failed   │ │ assignment│
    │ Account 1    │ │             │ │           │
    └──────┬───────┘ └─────────────┘ └───────────┘
           │
           ▼
    ┌──────────────┐
    │ Task 4 gets  │
    │ Account 1    │
    │ and executes │
    └──────────────┘

POLICY COMPARISON:
─────────────────────────────────────────────────────────────────
QUEUE:
  ✅ No task loss
  ✅ Graceful degradation
  ❌ Unbounded queue (memory risk)
  ❌ Increased latency

REJECT:
  ✅ Fast failure
  ✅ Predictable behavior
  ❌ Task loss (must retry at orchestrator level)
  ❌ Wastes device idle time

WAIT:
  ✅ Automatic retry
  ✅ Simple logic
  ❌ Thread blocking (wastes resources)
  ❌ Timeout risk (task may never get account)

ALERT (QUEUE + notification):
  ✅ Human-in-the-loop monitoring
  ✅ No task loss
  ❌ Requires alerting infrastructure
  ❌ Still has queue growth risk

RECOMMENDED FOR PRODUCTION: QUEUE or ALERT
```

---

## 7. Monitoring Dashboard Metrics

```
┌─────────────────────────────────────────────────────────────────┐
│              REAL-TIME POOL MONITORING (30s interval)            │
└─────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────┐
│ Pool Status                                                     │
├────────────────────────────────────────────────────────────────┤
│ Total Accounts:        50                                      │
│ Available:             35  ████████████████████░░░░░░░  70%    │
│ In Use:                12  █████░░░░░░░░░░░░░░░░░░░░░  24%    │
│ Blacklisted:            2  █░░░░░░░░░░░░░░░░░░░░░░░░░   4%    │
│ Failed:                 1  ░░░░░░░░░░░░░░░░░░░░░░░░░░   2%    │
│                                                                 │
│ Utilization:           24%  ████░░░░░░░░░░░░░░░░░░░░          │
│ Waiting Tasks:          0                                      │
│                                                                 │
│ Status: ✅ HEALTHY                                              │
└────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────┐
│ Top 10 Most Used Accounts (by assignment count)                │
├────────────────────────────────────────────────────────────────┤
│ 1. user1@gmail.com      145 assignments  ████████████████░░░░ │
│ 2. user2@gmail.com      138 assignments  ███████████████░░░░░ │
│ 3. user3@gmail.com      132 assignments  ██████████████░░░░░░ │
│ 4. user4@gmail.com      128 assignments  █████████████░░░░░░░ │
│ 5. user5@gmail.com      125 assignments  █████████████░░░░░░░ │
│ 6. user6@gmail.com      120 assignments  ████████████░░░░░░░░ │
│ 7. user7@gmail.com      118 assignments  ████████████░░░░░░░░ │
│ 8. user8@gmail.com      115 assignments  ███████████░░░░░░░░░ │
│ 9. user9@gmail.com      112 assignments  ███████████░░░░░░░░░ │
│10. user10@gmail.com     110 assignments  ███████████░░░░░░░░░ │
└────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────┐
│ Assignment Statistics                                           │
├────────────────────────────────────────────────────────────────┤
│ Total Assignments:     1,243                                   │
│ Successful:            1,156  (93.0%)                          │
│ Failed:                   87  (7.0%)                           │
│ Pending:                  12                                   │
│                                                                 │
│ Avg Assignment Duration: 42.5 seconds                          │
│ Pool Exhaustion Events:  3                                     │
│ Blacklist Events:        2                                     │
└────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────┐
│ Recent Alerts (Last 24 hours)                                   │
├────────────────────────────────────────────────────────────────┤
│ [2025-11-04 14:32:15] ⚠️  LOW POOL: 8/50 available (16%)      │
│ [2025-11-04 12:45:03] 🚫 BLACKLIST: user42@gmail.com (2FA)    │
│ [2025-11-04 10:22:41] 🚨 EXHAUSTED: 0/50 available            │
└────────────────────────────────────────────────────────────────┘
```

---

## 8. Thread Safety Visualization

```
┌─────────────────────────────────────────────────────────────────┐
│            CONCURRENT ACCOUNT ACCESS (16 devices)                │
└─────────────────────────────────────────────────────────────────┘

Time ────────────────────────────────────────────────────────▶

Thread 1 (Device A):  [──LOCK──][assign][───UNLOCK───]
                                    ▼
                               Account 1 locked

Thread 2 (Device B):       ⌛ [──LOCK──][assign][───UNLOCK───]
                           Wait    ▼
                                Account 2 locked

Thread 3 (Device C):              ⌛ [──LOCK──][assign][──UNLOCK──]
                                  Wait    ▼
                                       Account 3 locked

Thread 4 (Device D):                      ⌛ [──LOCK──][NONE (exhausted)]
                                          Wait    ▼
                                               Pool empty!

Thread 1 (Device A):                              [──LOCK──][release]
                                                       ▼
                                                  Account 1 freed

Thread 4 (Device D):                                  [──LOCK──][assign]
                                                           ▼
                                                      Account 1 locked
                                                      (reused!)

KEY:
─────────────────────────────────────────────────────────────────
[──LOCK──]     Thread acquires lock (blocks others)
[assign]       Account assignment logic
[───UNLOCK───] Thread releases lock
⌛             Thread waiting for lock
▼              State change

LOCK DURATION:
─────────────────────────────────────────────────────────────────
Typical:  5-10ms  (fast path)
Worst:    50ms    (with pool exhaustion handling)

CONTENTION:
─────────────────────────────────────────────────────────────────
16 devices @ 1 assignment/minute = 16 locks/minute
Lock hold time: ~10ms
Probability of contention: <0.3%

CONCLUSION: Lock contention is NEGLIGIBLE for 16 devices!
```

---

## 9. Error Recovery Paths

```
┌─────────────────────────────────────────────────────────────────┐
│                      ERROR RECOVERY FLOWS                        │
└─────────────────────────────────────────────────────────────────┘

ERROR 1: Account has 2FA enabled
─────────────────────────────────────────────────────────────────
DeviceAgent executes task
         │
         ▼
Executor attempts login
         │
         ▼
YouTube shows "Verify it's you" (2FA)
         │
         ▼
Executor detects 2FA screen
         │
         ▼
Return ExecResult(
    success=False,
    fatal=True,
    reason=LOGIN_REQUIRED,
    extra={"error": "2FA required"}
)
         │
         ▼
DeviceAgent calls release_account()
         │
         ▼
AccountAssignmentManager detects "2FA" in result
         │
         ▼
Calls account_manager.blacklist_account(
    email=account.email,
    reason="2FA_LOGIN_REQUIRED"
)
         │
         ▼
Account status = "blacklisted"
Account never used again!


ERROR 2: Network timeout during execution
─────────────────────────────────────────────────────────────────
DeviceAgent executes task
         │
         ▼
Executor times out after 60s
         │
         ▼
Return ExecResult(
    success=False,
    fatal=False,  ← Retryable!
    reason=NETWORK_429
)
         │
         ▼
DeviceAgent retry loop
         │
         ▼
Sleep backoff (5s, 10s, 20s...)
         │
         ▼
Retry with SAME account
         │
         ▼
Eventually succeeds or max retries
         │
         ▼
DeviceAgent calls release_account()
         │
         ▼
AccountAssignmentManager marks account available
Account can be reused!


ERROR 3: Unexpected exception in executor
─────────────────────────────────────────────────────────────────
DeviceAgent executes task
         │
         ▼
Executor raises exception
         │
         ▼
DeviceAgent catches in try/except
         │
         ▼
finally block ALWAYS runs:
    release_account(
        task_id,
        ExecResult(fatal=True, ...)
    )
         │
         ▼
Account marked as "failed" (not blacklisted)
         │
         ▼
Manual investigation required
Account can be manually reset to "available"


ERROR 4: Device crashes mid-execution
─────────────────────────────────────────────────────────────────
DeviceAgent executes task
         │
         ▼
Device loses power / OS crash
         │
         ▼
Account left in "in_use" state with lock
         │
         ▼
Next assignment attempt (any device)
         │
         ▼
AccountAssignmentManager._cleanup_stale_locks()
         │
         ▼
Checks lock_timestamp > 5 minutes old
         │
         ▼
Automatically unlocks stale account
         │
         ▼
Account becomes available again!
```

---

## Document End
