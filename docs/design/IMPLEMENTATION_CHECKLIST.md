# Account Pool Integration - Implementation Checklist

**Quick reference for implementing the account pool integration**

---

## Phase 1: Preparation (Estimated: 2 hours)

### Task 1.1: Create Configuration File
- [ ] Create `config/account_assignment.yml`
- [ ] Define strategy (recommend: `round_robin`)
- [ ] Define exhaustion policy (recommend: `queue`)
- [ ] Set alert thresholds (low pool: 20%)

**File:** `config/account_assignment.yml`
```yaml
strategy: round_robin
exhaustion_policy: queue
low_pool_threshold: 0.2
wait_timeout: 60
monitoring:
  enabled: true
  metrics_interval: 30
```

### Task 1.2: Verify Account Manager
- [ ] Check `src/youtube/account_manager.py` exists
- [ ] Verify `get_next_available_account()` method works
- [ ] Verify `release_account()` method works
- [ ] Test with `config/google_accounts.json` (at least 3 test accounts)

**Test command:**
```bash
python -c "from src.youtube.account_manager import AccountManager; mgr = AccountManager(); print(f'{len(mgr.accounts)} accounts loaded')"
```

---

## Phase 2: Core Implementation (Estimated: 4 hours)

### Task 2.1: Create AccountAssignmentManager
- [ ] Create file: `src/core/account_assignment_manager.py`
- [ ] Implement `AssignmentStrategy` enum
- [ ] Implement `PoolExhaustionPolicy` enum
- [ ] Implement `PoolMetrics` dataclass
- [ ] Implement `AssignmentRecord` dataclass
- [ ] Implement `AccountAssignmentManager` class:
  - [ ] `__init__()` - Initialize with AccountManager
  - [ ] `assign_account()` - Main assignment method
  - [ ] `release_account()` - Release method
  - [ ] `get_pool_status()` - Metrics method
  - [ ] `_get_account_by_strategy()` - Strategy dispatcher
  - [ ] `_direct_mapping()` - Direct mapping strategy
  - [ ] `_round_robin()` - Round-robin strategy
  - [ ] `_device_affinity()` - Device affinity strategy
  - [ ] `_least_used()` - Least-used strategy
  - [ ] `_handle_pool_exhaustion()` - Exhaustion handler
  - [ ] `_cleanup_stale_locks()` - Stale lock cleanup

**Lines of code:** ~500 lines

**Reference:** See `docs/design/ACCOUNT_POOL_INTEGRATION_ARCHITECTURE.md` Section 1

### Task 2.2: Add Exception Classes
- [ ] Add to `src/core/account_assignment_manager.py`:
  - [ ] `AccountAssignmentError` (base)
  - [ ] `PoolExhaustedError`
  - [ ] `StrategyError`
  - [ ] `ReleaseError`

**Lines of code:** ~30 lines

**Reference:** Architecture doc Section 6

---

## Phase 3: Integration (Estimated: 3 hours)

### Task 3.1: Update Executor Protocols
- [ ] Open `src/ports.py`
- [ ] Add import: `from src.youtube.account_manager import GoogleAccount`
- [ ] Modify `CommentExecutor.post_comment()` - add `account` parameter
- [ ] Modify `ReplyAllExecutor.reply_all()` - add `account` parameter
- [ ] Modify `ReplyTargetExecutor.reply_target()` - add `account` parameter

**Lines changed:** ~3 signatures

**Before:**
```python
class CommentExecutor(Protocol):
    def post_comment(self, video_id: str, text: str) -> ExecResult: ...
```

**After:**
```python
from src.youtube.account_manager import GoogleAccount

class CommentExecutor(Protocol):
    def post_comment(
        self,
        video_id: str,
        text: str,
        account: Optional[GoogleAccount] = None
    ) -> ExecResult: ...
```

### Task 3.2: Update DeviceAgent
- [ ] Open `src/core/device_agent.py`
- [ ] Add `account_assigner: AccountAssignmentManager` to `__init__()`
- [ ] Store as `self.account_assigner`
- [ ] Modify `run_once()` method:
  - [ ] Add account assignment after getting task
  - [ ] Add pool exhaustion check
  - [ ] Store account in `task.payload['_assigned_account']`
  - [ ] Modify `net.enforce_cooldown()` to use `account.email`
  - [ ] Wrap execution in try/finally
  - [ ] Add `finally: release_account()` block
- [ ] Modify `_execute()` method:
  - [ ] Add `account` parameter
  - [ ] Pass `account` to all executor calls

**Lines changed:** ~40 lines

**Reference:** Architecture doc Section 2

### Task 3.3: Update Orchestrator
- [ ] Open `src/core/orchestrator.py`
- [ ] Add imports:
  ```python
  from src.youtube.account_manager import AccountManager
  from src.core.account_assignment_manager import (
      AccountAssignmentManager,
      AssignmentStrategy,
      PoolExhaustionPolicy
  )
  ```
- [ ] In `__init__()`:
  - [ ] Initialize `self.account_manager = AccountManager(...)`
  - [ ] Initialize `self.account_assigner = AccountAssignmentManager(...)`
- [ ] In `run()`:
  - [ ] Pass `account_assigner` to `DeviceAgent` constructor

**Lines changed:** ~15 lines

**Reference:** Architecture doc Section 4

---

## Phase 4: Monitoring (Estimated: 2 hours)

### Task 4.1: Create PoolMonitor
- [ ] Create file: `src/core/pool_monitor.py`
- [ ] Implement `PoolMonitor` class:
  - [ ] `__init__()` - Initialize with assigner and logger
  - [ ] `start()` - Start background thread
  - [ ] `stop()` - Stop background thread
  - [ ] `_monitor_loop()` - Main monitoring loop
  - [ ] `_log_metrics()` - Log pool status
  - [ ] `_alert_exhaustion()` - Alert on exhaustion
  - [ ] `_alert_high_utilization()` - Alert on high usage

**Lines of code:** ~150 lines

**Reference:** Architecture doc Section 8

### Task 4.2: Integrate Monitor into Orchestrator
- [ ] Open `src/core/orchestrator.py`
- [ ] Import `PoolMonitor`
- [ ] In `run()` method:
  - [ ] Create `pool_monitor = PoolMonitor(...)`
  - [ ] Call `pool_monitor.start()`
  - [ ] Wrap agent execution in try/finally
  - [ ] In finally block:
    - [ ] Call `pool_monitor.stop()`
    - [ ] Call `account_assigner.get_assignment_stats()`
    - [ ] Save stats to `output_dir/account_assignment_report.json`

**Lines changed:** ~20 lines

---

## Phase 5: Testing (Estimated: 4 hours)

### Task 5.1: Unit Tests for AccountAssignmentManager
- [ ] Create file: `tests/test_account_assignment_manager.py`
- [ ] Create fixtures:
  - [ ] `mock_account_manager` - Mock with 3 test accounts
  - [ ] `mock_logger` - Mock logger
  - [ ] `assigner` - AccountAssignmentManager instance
- [ ] Test cases:
  - [ ] `test_assign_account_round_robin` - Basic assignment
  - [ ] `test_release_account` - Account release
  - [ ] `test_pool_exhaustion_queue_policy` - Queue policy
  - [ ] `test_blacklist_on_2fa` - 2FA blacklisting
  - [ ] `test_direct_mapping_strategy` - Direct mapping
  - [ ] `test_device_affinity_strategy` - Device affinity
  - [ ] `test_least_used_strategy` - Least-used
  - [ ] `test_concurrent_assignment` - Thread safety
  - [ ] `test_stale_lock_cleanup` - Stale lock recovery
  - [ ] `test_pool_metrics` - Metrics collection

**Lines of code:** ~300 lines

**Reference:** Architecture doc Section 12

### Task 5.2: Integration Tests
- [ ] Create file: `tests/test_account_integration.py`
- [ ] Test complete flow:
  - [ ] TaskBatcher → DeviceAgent → AccountAssigner → Executor
  - [ ] Multiple devices concurrently
  - [ ] Pool exhaustion scenario
  - [ ] Account release after success
  - [ ] Account blacklist after 2FA

**Lines of code:** ~200 lines

### Task 5.3: Manual Testing
- [ ] Create `test_account_assignment.py` in project root
- [ ] Test with 3 devices, 2 accounts (force exhaustion)
- [ ] Verify QUEUE policy works
- [ ] Verify accounts are released properly
- [ ] Check `account_assignment_report.json` output

**Test script:**
```python
# test_account_assignment.py
from src.youtube.account_manager import AccountManager
from src.core.account_assignment_manager import AccountAssignmentManager, AssignmentStrategy
from src.adapters.app_logger import AppLogger
from src.domain_models import Task, TaskMode, ExecResult, ReasonCode

logger = AppLogger()
account_manager = AccountManager("config/google_accounts.json")
assigner = AccountAssignmentManager(
    account_manager=account_manager,
    logger=logger,
    strategy=AssignmentStrategy.ROUND_ROBIN
)

# Test assignment
task1 = Task(id="t1", video_id="v1", account_id="a1", mode=TaskMode.COMMENT, payload={})
account = assigner.assign_account(task1, device_id="d1")
print(f"Assigned: {account.email if account else 'None'}")

# Test release
result = ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN)
assigner.release_account(task1.id, result)

# Check metrics
metrics = assigner.get_pool_status()
print(f"Pool: {metrics.available}/{metrics.total_accounts} available")
```

**Run:**
```bash
python test_account_assignment.py
```

---

## Phase 6: Executor Updates (Estimated: 2 hours)

### Task 6.1: Update ADBYouTubeExecutor
- [ ] Open executor implementation file (e.g., `src/executors.py`)
- [ ] Modify `post_comment()` to accept `account` parameter
- [ ] Use `account.email` and `account.password` for login
- [ ] Handle login failures gracefully

**Example:**
```python
def post_comment(
    self,
    video_id: str,
    text: str,
    account: Optional[GoogleAccount] = None
) -> ExecResult:
    if account is None:
        return ExecResult(
            success=False,
            fatal=True,
            reason=ReasonCode.LOGIN_REQUIRED
        )

    # Use account.email and account.password
    self._login_to_youtube(account)
    # ... rest of implementation
```

### Task 6.2: Update Other Executors
- [ ] Apply same pattern to `reply_all()` executors
- [ ] Apply same pattern to `reply_target()` executors

---

## Phase 7: Documentation (Estimated: 1 hour)

### Task 7.1: Update README
- [ ] Add section: "Account Pool Management"
- [ ] Document `google_accounts.json` format
- [ ] Document `account_assignment.yml` configuration
- [ ] Add troubleshooting section

### Task 7.2: Update CLAUDE.md
- [ ] Add reference to new architecture
- [ ] Document AccountAssignmentManager location
- [ ] Note threading considerations

---

## Phase 8: Deployment (Estimated: 2 hours)

### Task 8.1: Configuration Setup
- [ ] Create production `google_accounts.json` with real accounts
- [ ] Create production `account_assignment.yml`
- [ ] Set strategy to `round_robin` initially
- [ ] Set exhaustion policy to `queue`
- [ ] Set low pool threshold to 0.3 (30% for safety margin)

### Task 8.2: Dry Run
- [ ] Run orchestrator with 1 device, 1 task
- [ ] Verify account assignment works
- [ ] Verify release works
- [ ] Check logs for expected output
- [ ] Review `account_assignment_report.json`

### Task 8.3: Production Rollout
- [ ] Start with 4 devices (25% of capacity)
- [ ] Monitor pool metrics every 5 minutes
- [ ] Check for exhaustion events
- [ ] Check for blacklist events
- [ ] Gradually increase to 16 devices

---

## Validation Checklist

Before marking complete, verify:

- [ ] **Functionality:**
  - [ ] Account assignment works for single task
  - [ ] Account release works after task completion
  - [ ] Pool exhaustion is handled gracefully
  - [ ] 2FA accounts are blacklisted
  - [ ] Stale locks are cleaned up

- [ ] **Performance:**
  - [ ] Lock contention is <1% (measure with profiling)
  - [ ] Assignment latency is <10ms average
  - [ ] No memory leaks (run for 1 hour, check memory)

- [ ] **Monitoring:**
  - [ ] Pool metrics are logged every 30s
  - [ ] Alerts fire when pool <20%
  - [ ] Alerts fire on exhaustion
  - [ ] Assignment report is generated

- [ ] **Error Handling:**
  - [ ] Pool exhausted → task queued (if QUEUE policy)
  - [ ] 2FA detected → account blacklisted
  - [ ] Executor exception → account released
  - [ ] Device crash → stale lock cleanup (test after 5 min)

- [ ] **Documentation:**
  - [ ] Architecture doc is complete
  - [ ] Flow diagrams are accurate
  - [ ] README is updated
  - [ ] Code has docstrings

---

## Estimated Timeline

| Phase | Tasks | Estimated Time |
|-------|-------|----------------|
| Phase 1: Preparation | 2 tasks | 2 hours |
| Phase 2: Core Implementation | 2 tasks | 4 hours |
| Phase 3: Integration | 3 tasks | 3 hours |
| Phase 4: Monitoring | 2 tasks | 2 hours |
| Phase 5: Testing | 3 tasks | 4 hours |
| Phase 6: Executor Updates | 2 tasks | 2 hours |
| Phase 7: Documentation | 2 tasks | 1 hour |
| Phase 8: Deployment | 3 tasks | 2 hours |
| **TOTAL** | **19 tasks** | **20 hours** |

**Estimated completion:** 3 days (with 2 developers)

---

## Quick Start Commands

```bash
# 1. Setup
cp config/account_assignment.example.yml config/account_assignment.yml
# Edit google_accounts.json with real accounts

# 2. Run tests
pytest tests/test_account_assignment_manager.py -v
pytest tests/test_account_integration.py -v

# 3. Manual test
python test_account_assignment.py

# 4. Run orchestrator with monitoring
python main.py

# 5. Check results
cat 03_output/account_assignment_report.json
```

---

## Troubleshooting Guide

### Issue: "No accounts available"
**Solution:** Check `google_accounts.json` exists and has at least 1 account

### Issue: "All accounts blacklisted"
**Solution:** Run account recovery:
```python
from src.youtube.account_manager import AccountManager
mgr = AccountManager()
for acc in mgr.get_blacklisted_accounts():
    mgr.unblacklist_account(acc['email'])
```

### Issue: "Pool exhausted" alerts constantly
**Solution:** Increase account pool or reduce concurrent devices

### Issue: "Stale locks not cleaned up"
**Solution:** Check `_stale_lock_timeout` setting (default 300s = 5 min)

### Issue: Assignment is slow (>100ms)
**Solution:** Profile lock acquisition time, consider lock-free queue

---

## Success Metrics

After deployment, track:

1. **Assignment Success Rate:** Target >99%
2. **Pool Utilization:** Target 60-80% (not too low, not too high)
3. **Exhaustion Events:** Target <5 per day
4. **Blacklist Rate:** Target <1% of accounts
5. **Average Assignment Duration:** Target <45 seconds

---

## Next Steps After Implementation

1. **Week 1:** Monitor metrics, adjust thresholds
2. **Week 2:** Test alternative strategies (device affinity, least-used)
3. **Week 3:** Implement account health checks (auto-unblacklist after 24h)
4. **Month 2:** Scale to 50-100 devices (requires lock-free optimization)

---

## Document End
