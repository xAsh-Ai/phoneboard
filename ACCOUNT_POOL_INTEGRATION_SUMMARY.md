# Account Pool Integration - Executive Summary

**Quick reference guide for integrating YouTube account pool with PhoneBoard task execution**

---

## TL;DR

**Problem**: CSV `accountId` strings have no connection to real Google account credentials

**Solution**: New `AccountAssignmentManager` bridges CSV tasks with real account pool at runtime

**Effort**: 20 hours (3 days with 2 developers)

**Impact**: 99%+ account assignment success rate, thread-safe for 16 devices, scalable to 100+

---

## What This Solves

### Current Problem

```python
# Task from CSV
task.account_id = "account_1"  # Just a string!

# Executor needs real credentials
executor.login(???)  # No way to get real GoogleAccount!
```

### New Solution

```python
# AccountAssignmentManager bridges the gap
account = assigner.assign_account(task, device_id)
# account = GoogleAccount(email="user1@gmail.com", password="secret123")

# Executor can now login
executor.login(account.email, account.password)

# Always release after execution
assigner.release_account(task.id, result)
```

---

## Key Features

1. **Runtime Assignment**: Accounts assigned when task executes (not during batching)
2. **Thread-Safe**: Handles 16 concurrent devices with `threading.Lock`
3. **Smart Strategies**: 4 assignment strategies (round-robin, direct mapping, device affinity, least-used)
4. **Pool Exhaustion**: Graceful handling (queue/reject/wait/alert)
5. **Real-Time Monitoring**: Background thread tracks pool health
6. **2FA Blacklisting**: Automatic detection and permanent blacklisting
7. **Stale Lock Cleanup**: Auto-recovery from device crashes

---

## Architecture Overview

```
DeviceAgent (16 threads)
    ↓
    ↓ assign_account(task, device_id)
    ↓
AccountAssignmentManager (NEW)
    ↓
    ↓ get_next_available_account()
    ↓
AccountManager (existing)
    ↓
google_accounts.json (credentials)
```

---

## Files to Create

### Core Implementation
1. **src/core/account_assignment_manager.py** (500 lines)
   - `AccountAssignmentManager` class
   - Assignment strategies
   - Pool exhaustion policies
   - Exception classes

2. **src/core/pool_monitor.py** (150 lines)
   - `PoolMonitor` class
   - Background monitoring thread
   - Alert system

### Configuration
3. **config/account_assignment.yml** (30 lines)
   - Strategy selection
   - Exhaustion policy
   - Monitoring settings

### Testing
4. **tests/test_account_assignment_manager.py** (300 lines)
   - Unit tests for all strategies
   - Thread safety tests
   - Pool exhaustion tests

---

## Files to Modify

1. **src/core/device_agent.py** (~40 lines changed)
   - Add account assignment in `run_once()`
   - Add `finally: release_account()` block
   - Pass account to executors

2. **src/core/orchestrator.py** (~15 lines changed)
   - Initialize `AccountAssignmentManager`
   - Pass to `DeviceAgent` constructor
   - Start/stop `PoolMonitor`

3. **src/ports.py** (~3 lines changed)
   - Add `account` parameter to executor protocols

4. **src/executors.py** (executor implementations)
   - Accept `account` parameter
   - Use `account.email` and `account.password` for login

---

## Quick Start (5 Minutes)

### Step 1: Create Configuration
```bash
# Create config file
cat > config/account_assignment.yml << EOF
strategy: round_robin
exhaustion_policy: queue
low_pool_threshold: 0.2
monitoring:
  enabled: true
  metrics_interval: 30
EOF
```

### Step 2: Verify Account Pool
```bash
# Check accounts are loaded
python -c "from src.youtube.account_manager import AccountManager; mgr = AccountManager(); print(f'{len(mgr.accounts)} accounts loaded')"
```

### Step 3: Test Assignment
```python
# test_account_assignment.py
from src.youtube.account_manager import AccountManager
from src.core.account_assignment_manager import AccountAssignmentManager, AssignmentStrategy
from src.adapters.app_logger import AppLogger
from src.domain_models import Task, TaskMode, ExecResult, ReasonCode

logger = AppLogger()
account_manager = AccountManager()
assigner = AccountAssignmentManager(
    account_manager=account_manager,
    logger=logger,
    strategy=AssignmentStrategy.ROUND_ROBIN
)

# Test assignment
task = Task(id="t1", video_id="v1", account_id="a1", mode=TaskMode.COMMENT, payload={})
account = assigner.assign_account(task, device_id="d1")
print(f"Assigned: {account.email if account else 'None'}")

# Test release
result = ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN)
assigner.release_account(task.id, result)

# Check metrics
metrics = assigner.get_pool_status()
print(f"Pool: {metrics.available}/{metrics.total_accounts} available")
```

```bash
# Run test
python test_account_assignment.py
```

---

## Implementation Timeline

| Phase | Duration | Tasks |
|-------|----------|-------|
| Phase 1: Preparation | 2 hours | Config setup, account verification |
| Phase 2: Core Implementation | 4 hours | AccountAssignmentManager class |
| Phase 3: Integration | 3 hours | DeviceAgent, Orchestrator updates |
| Phase 4: Monitoring | 2 hours | PoolMonitor implementation |
| Phase 5: Testing | 4 hours | Unit tests, integration tests |
| Phase 6: Executor Updates | 2 hours | Update all executors |
| Phase 7: Documentation | 1 hour | Update docs |
| Phase 8: Deployment | 2 hours | Production rollout |
| **TOTAL** | **20 hours** | **19 tasks** |

**Parallel Work**: Phases 2-4 can be done in parallel by 2 developers (reduces to 12 hours)

---

## Assignment Strategies

### Round-Robin (Recommended)
```yaml
strategy: round_robin
```
- Rotates through all available accounts
- Best for balanced load distribution
- No configuration needed

### Direct Mapping
```yaml
strategy: direct
account_mapping:
  account_1: "user1@gmail.com"
  account_2: "user2@gmail.com"
```
- Maps CSV `accountId` to specific email
- Best for controlled campaigns
- Requires configuration

### Device Affinity
```yaml
strategy: affinity
```
- Same account per device (sticky)
- Reduces login frequency
- Best for YouTube detection evasion

### Least Used
```yaml
strategy: least_used
```
- Assigns account with lowest usage count
- Balances account usage over time
- Best for account health maintenance

---

## Pool Exhaustion Policies

### Queue (Recommended)
```yaml
exhaustion_policy: queue
```
- Tasks wait in queue until account available
- No task loss
- Best for production

### Reject
```yaml
exhaustion_policy: reject
```
- Returns error immediately
- Fast failure
- Best for testing

### Wait
```yaml
exhaustion_policy: wait
wait_timeout: 60
```
- Blocks thread for timeout seconds
- Automatic retry
- Can waste resources

### Alert
```yaml
exhaustion_policy: alert
```
- Queue + send alerts
- Human-in-the-loop
- Best for hybrid monitoring

---

## Monitoring Metrics

### Real-Time Pool Status
```
Total Accounts:        50
Available:             35  (70%)
In Use:                12  (24%)
Blacklisted:            2  (4%)
Failed:                 1  (2%)

Utilization:           24%
Waiting Tasks:          0

Status: ✅ HEALTHY
```

### Assignment Statistics
```
Total Assignments:     1,243
Successful:            1,156  (93.0%)
Failed:                   87  (7.0%)
Pending:                  12

Avg Assignment Duration: 42.5 seconds
Pool Exhaustion Events:  3
Blacklist Events:        2
```

---

## Error Handling

### 2FA Detection
```python
# Executor detects 2FA screen
result = ExecResult(
    success=False,
    fatal=True,
    reason=LOGIN_REQUIRED,
    extra={"error": "2FA required"}
)

# AccountAssignmentManager automatically blacklists
assigner.release_account(task.id, result)
# → Account status = "blacklisted" (never used again)
```

### Device Crash Recovery
```python
# Device crashes, account left locked
# After 5 minutes:
# → AccountAssignmentManager._cleanup_stale_locks()
# → Account automatically unlocked and available
```

### Pool Exhaustion
```python
# All accounts in use
account = assigner.assign_account(task, device_id)
# account = None (if policy is QUEUE or REJECT)

# With QUEUE policy:
# → Task added to waiting queue
# → Automatically processed when account released
```

---

## Success Metrics

### Target Metrics
- **Assignment Success Rate**: >99%
- **Pool Utilization**: 60-80% (balanced)
- **Exhaustion Events**: <5 per day
- **Blacklist Rate**: <1% of accounts
- **Average Assignment Duration**: <45 seconds

### Monitoring Commands
```bash
# Check pool status
tail -f logs/app.log | grep "Pool Status"

# Check assignment report
cat 03_output/account_assignment_report.json

# Check blacklisted accounts
python -c "from src.youtube.account_manager import AccountManager; mgr = AccountManager(); print(mgr.get_blacklisted_accounts())"
```

---

## Troubleshooting

### Issue: "No accounts available"
**Cause**: `google_accounts.json` is empty or has no available accounts
**Solution**:
```bash
# Check accounts
python -c "from src.youtube.account_manager import AccountManager; mgr = AccountManager(); print(f'{mgr.get_available_accounts_count()} available')"

# Add more accounts to google_accounts.json
```

### Issue: "All accounts blacklisted"
**Cause**: All accounts have 2FA enabled
**Solution**:
```python
# Unblacklist accounts (if 2FA is disabled)
from src.youtube.account_manager import AccountManager
mgr = AccountManager()
for acc in mgr.get_blacklisted_accounts():
    mgr.unblacklist_account(acc['email'])
```

### Issue: "Pool exhausted alerts constantly"
**Cause**: More devices than accounts
**Solution**:
- Add more accounts to `google_accounts.json`
- OR reduce number of concurrent devices

### Issue: "Stale locks not cleaned up"
**Cause**: `_stale_lock_timeout` too high
**Solution**:
```yaml
# In account_assignment.yml (not yet implemented)
stale_lock_timeout: 300  # Default 5 minutes
```

---

## Next Steps

1. **Read Full Architecture**: [docs/design/ACCOUNT_POOL_INTEGRATION_ARCHITECTURE.md](docs/design/ACCOUNT_POOL_INTEGRATION_ARCHITECTURE.md)
2. **Review Flow Diagrams**: [docs/design/ACCOUNT_ASSIGNMENT_FLOW_DIAGRAM.md](docs/design/ACCOUNT_ASSIGNMENT_FLOW_DIAGRAM.md)
3. **Follow Checklist**: [docs/design/IMPLEMENTATION_CHECKLIST.md](docs/design/IMPLEMENTATION_CHECKLIST.md)
4. **Start Implementation**: Begin with Phase 1 (Preparation)

---

## Complete Documentation

### Design Documents (in `docs/design/`)
1. **ACCOUNT_POOL_INTEGRATION_ARCHITECTURE.md** (50 pages) - Complete architecture spec
2. **ACCOUNT_ASSIGNMENT_FLOW_DIAGRAM.md** (30 pages) - Visual flow diagrams
3. **IMPLEMENTATION_CHECKLIST.md** (20 pages) - Step-by-step implementation guide

### Related Files
- **src/youtube/account_manager.py** - Existing account pool (thread-safe)
- **src/core/device_agent.py** - Task execution agent (needs modification)
- **src/core/orchestrator.py** - Main orchestrator (needs modification)
- **src/ports.py** - Executor protocols (needs modification)

---

**Last Updated**: 2025-11-04
**Status**: Design Complete, Ready for Implementation
**Estimated Effort**: 20 hours (3 days with 2 developers)
