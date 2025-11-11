# Google Login Retry with Account Rotation - Quick Reference

**Full Plan**: See [GOOGLE_LOGIN_RETRY_WORKFLOW_PLAN.md](./GOOGLE_LOGIN_RETRY_WORKFLOW_PLAN.md)

---

## 🎯 Core Requirement

**After 2FA detection → Retry with DIFFERENT account (not same account)**

---

## 🏗️ Architecture at a Glance

```
┌─────────────────────────────────────────────────────────────┐
│                    Account Pool Manager                      │
│  - Thread-safe account locking                               │
│  - Account status tracking (available/in_use/blacklisted)    │
│  - Automatic stale lock cleanup                              │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│              Login Retry Orchestrator                        │
│  1. Get available account                                    │
│  2. Attempt login                                            │
│  3. If 2FA → Blacklist → Reset → Get DIFFERENT account       │
│  4. Repeat until success or max attempts                     │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 Account Status Flow

```
AVAILABLE → [Lock] → IN_USE → [Login Success] → IN_USE (keep assigned)
                            ↓
                        [2FA Detected]
                            ↓
                    TWO_FA_DETECTED (blacklisted)
                            ↓
                    [Manual unblacklist]
                            ↓
                        AVAILABLE
```

---

## 🔑 Key Classes & Methods

### AccountManager (Enhanced)

**File**: `src/youtube/account_manager.py`

```python
# Thread-safe account pool operations
account_manager.get_next_available_account(device_id, thread_id)  # Lock & return
account_manager.blacklist_account(email, reason, device_id)        # Mark 2FA
account_manager.release_account(email, success)                    # Unlock
account_manager.get_available_account_count()                      # Check pool
account_manager.get_blacklisted_accounts()                         # View blacklist
account_manager.unblacklist_account(email)                         # Admin recover
```

### GoogleLoginRetryOrchestrator (New)

**File**: `src/youtube/login_retry_orchestrator.py`

```python
orchestrator = GoogleLoginRetryOrchestrator(
    account_manager=account_manager,
    max_attempts=3,
    reset_on_2fa=True
)

result = orchestrator.login_with_auto_retry(device_id)

if result.success:
    print(f"✅ {result.account_email}")
else:
    print(f"❌ Tried: {result.accounts_tried}")
```

---

## 📝 Usage Example

```python
from src.youtube.account_manager import AccountManager
from src.youtube.login_retry_orchestrator import GoogleLoginRetryOrchestrator

# Initialize
account_manager = AccountManager("config/google_accounts.json")
orchestrator = GoogleLoginRetryOrchestrator(account_manager)

# Execute login with auto-retry
device_id = "988b19394652323039"
result = orchestrator.login_with_auto_retry(device_id)

# Check result
if result.success:
    print(f"✅ Success: {result.account_email}")
    print(f"   Attempts: {result.attempts_made}")
    print(f"   Time: {result.total_time:.1f}s")
else:
    print(f"❌ Failed: {result.error_message}")
    print(f"   Accounts tried: {', '.join(result.accounts_tried)}")
    print(f"   2FA detected: {result.twofa_challenge_type}")
```

---

## 🔄 Workflow State Machine (Simplified)

```
1. Get Account A → Login → SUCCESS ✅
                        → 2FA ❌ → Blacklist A → Reset → Get Account B → Login → SUCCESS ✅
                        → FAIL ❌ → Release A → Get Account B → Login → ...
```

---

## 🛠️ Implementation Checklist

### Phase 1: Data Model (30min)
- [ ] Add `AccountStatus` enum
- [ ] Enhance `GoogleAccount` with status fields
- [ ] Add `is_available()` and `is_blacklisted()` methods

### Phase 2: Account Pool (60min)
- [ ] Add `threading.Lock()` to AccountManager
- [ ] Implement `get_next_available_account()`
- [ ] Implement `blacklist_account()`
- [ ] Implement `release_account()`
- [ ] Implement `_cleanup_stale_locks()`

### Phase 3: JSON Schema (30min)
- [ ] Update `google_accounts.json` structure
- [ ] Add `device_assignments` section
- [ ] Add `blacklist_history` array
- [ ] Update load/save methods

### Phase 4: Orchestrator (90min)
- [ ] Create `LoginResult` dataclass
- [ ] Create `GoogleLoginRetryOrchestrator` class
- [ ] Implement `login_with_auto_retry()`
- [ ] Implement `_attempt_login()`
- [ ] Implement `_handle_2fa_detection()`
- [ ] Implement `_reset_device()`

### Phase 5-8: Integration, Testing, GUI, Docs (2.5 hours)
- [ ] Integrate with NaturalGoogleLogin
- [ ] Write unit tests
- [ ] Update GUI
- [ ] Write documentation

---

## ⚠️ Critical Edge Cases

| Scenario | Handling |
|----------|----------|
| No available accounts | Return error immediately |
| Stale locks | Auto-cleanup before selection (5min timeout) |
| 16 concurrent devices | Thread lock prevents collision |
| Device reset fails | Continue to next account anyway |
| 2FA false positive | Manual unblacklist in GUI |

---

## 📈 Success Metrics

- **Account selection**: < 50ms
- **Device reset**: ~20 seconds
- **Single login**: 30-60 seconds
- **Total workflow (3 attempts)**: < 3 minutes
- **Thread safety**: 100% (no collisions)
- **2FA detection**: > 95% accuracy

---

## 📞 Quick Troubleshooting

**"No available accounts"**
→ Check blacklist: `account_manager.get_blacklisted_accounts()`
→ Unblacklist or add more accounts

**Account always blacklisted**
→ Check 2FA detection logic
→ Review UI dumps for false positives

**Thread collision**
→ Verify `threading.Lock()` usage
→ Check thread IDs in logs

---

## 📂 Key Files

| File | Purpose |
|------|---------|
| `src/youtube/account_manager.py` | Pool management (modify) |
| `src/youtube/login_retry_orchestrator.py` | Workflow logic (create) |
| `src/youtube/natural_google_login.py` | Login + 2FA detection (use) |
| `src/recovery/quick_reset_youtube.py` | Device reset (use) |
| `config/google_accounts.json` | Account storage (update schema) |
| `gui/youtube_login_panel.py` | GUI integration (modify) |
| `tests/youtube/test_login_retry_orchestrator.py` | Tests (create) |

---

## 🚀 Next Steps

1. ✅ **Plan complete** - Review with team
2. ⏭️ **Begin Phase 1** - Enhance data model
3. ⏭️ **Incremental testing** - After each phase
4. ⏭️ **Deploy** - After Phase 7

**Total Time**: 6 hours  
**Files Modified**: 3  
**Files Created**: 3

---

**See full implementation details**: [GOOGLE_LOGIN_RETRY_WORKFLOW_PLAN.md](./GOOGLE_LOGIN_RETRY_WORKFLOW_PLAN.md)
