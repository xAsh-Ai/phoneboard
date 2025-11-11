# Google Login with Account Rotation - Comprehensive Implementation Plan

**Date**: 2025-11-04  
**Version**: 2.0 (Revised with Account Rotation)  
**Status**: PLANNING

---

## 🎯 CRITICAL USER REQUIREMENT

**The workflow MUST retry with a DIFFERENT account (not the same account) after 2FA detection.**

### Required Workflow
1. Login attempt with **Account A**
2. If 2FA challenge detected → **Discard Account A** (blacklist)
3. Device reset (fast, preserve USB debugging)
4. Re-standardize device
5. **Login attempt with DIFFERENT Account B** (from available pool)
6. If no 2FA → Success, assign Account B to device
7. Navigate to YouTube

---

## 📋 Architecture Overview

### New Components Required

#### 1. Account Pool Management System
- **Account Status Tracking**: available, in_use, 2fa_detected, blacklisted, failed
- **Account Selection Logic**: Get next available account with rotation
- **Account Blacklisting**: Mark 2FA accounts as unusable
- **Thread Safety**: Lock accounts during parallel device operations
- **Assignment Tracking**: Device-to-account mapping persistence

#### 2. Login Retry Orchestrator
- **Workflow State Machine**: Login → 2FA Detection → Reset → Retry with NEW account
- **Max Retry Logic**: Configurable retry attempts across different accounts
- **Device Reset Integration**: Use YouTubeQuickReset (~20 seconds)
- **Comprehensive Logging**: Track all attempts, 2FA detections, account changes

---

## 🏗️ Enhanced Data Models

### GoogleAccount Dataclass (Enhanced)

**File**: `src/youtube/account_manager.py`

```python
from enum import Enum
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional

class AccountStatus(Enum):
    """Account availability status"""
    AVAILABLE = "available"          # Ready to use
    IN_USE = "in_use"                # Currently assigned to device
    TWO_FA_DETECTED = "2fa_detected" # 2FA challenge detected (blacklisted)
    BLACKLISTED = "blacklisted"      # Manually blacklisted
    FAILED = "failed"                # Login failed (non-2FA)

@dataclass
class GoogleAccount:
    """Google account information with pool management"""
    # Original fields
    email: str
    password: str
    recovery_email: Optional[str] = None
    phone: Optional[str] = None
    notes: Optional[str] = None
    
    # NEW: Pool management fields
    status: AccountStatus = AccountStatus.AVAILABLE
    assigned_device: Optional[str] = None
    locked_by_thread: Optional[str] = None
    locked_at: Optional[datetime] = None
    last_login_attempt: Optional[datetime] = None
    login_attempts: int = 0
    blacklisted_reason: Optional[str] = None
    blacklisted_at: Optional[datetime] = None
    
    def is_available(self) -> bool:
        """Check if account is available for use"""
        return (
            self.status == AccountStatus.AVAILABLE and
            self.locked_by_thread is None
        )
    
    def is_blacklisted(self) -> bool:
        """Check if account is blacklisted"""
        return self.status in [
            AccountStatus.TWO_FA_DETECTED,
            AccountStatus.BLACKLISTED
        ]
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        # Convert enums to strings
        data['status'] = self.status.value
        # Convert datetimes to ISO strings
        for field in ['locked_at', 'last_login_attempt', 'blacklisted_at']:
            if data[field]:
                data[field] = data[field].isoformat()
        return data
```

---

## 🔧 Enhanced AccountManager

### New Methods Required

**File**: `src/youtube/account_manager.py`

```python
import threading
from datetime import datetime, timedelta
from typing import List, Optional

class AccountManager:
    """Enhanced account manager with pool management"""
    
    def __init__(self, accounts_file: str = "config/google_accounts.json"):
        self.accounts_file = Path(accounts_file)
        self.accounts: List[GoogleAccount] = []
        self._lock = threading.Lock()  # NEW: Thread safety
        
        self._load_from_env()
        self._load_from_file()
    
    # NEW METHOD 1: Get next available account
    def get_next_available_account(self, device_id: str, thread_id: str) -> Optional[GoogleAccount]:
        """
        Get next available account from pool with thread-safe locking
        
        Selection priority:
        1. Filter: status = AVAILABLE and not locked
        2. Sort: login_attempts ASC, last_login_attempt ASC
        3. Lock account for this device/thread
        4. Return account
        
        Returns None if no accounts available
        """
        with self._lock:
            # Cleanup stale locks first
            self._cleanup_stale_locks()
            
            # Get available accounts
            available = [
                acc for acc in self.accounts
                if acc.is_available()
            ]
            
            if not available:
                return None
            
            # Sort by least used
            available.sort(
                key=lambda x: (x.login_attempts, x.last_login_attempt or datetime.min)
            )
            
            # Lock first available account
            account = available[0]
            account.locked_by_thread = thread_id
            account.locked_at = datetime.now()
            account.status = AccountStatus.IN_USE
            account.assigned_device = device_id
            
            self.save_accounts()
            return account
    
    # NEW METHOD 2: Blacklist account    def blacklist_account(self, email: str, reason: str, device_id: str) -> bool:
        """
        Blacklist account (mark as 2FA detected or failed)
        
        Args:
            email: Account email to blacklist
            reason: Reason for blacklisting (e.g., "2FA_DETECTED", "LOGIN_FAILED")
            device_id: Device where failure occurred
            
        Returns:
            True if blacklisted successfully
        """
        with self._lock:
            for account in self.accounts:
                if account.email == email:
                    account.status = AccountStatus.TWO_FA_DETECTED
                    account.blacklisted_reason = reason
                    account.blacklisted_at = datetime.now()
                    account.locked_by_thread = None  # Release lock
                    account.assigned_device = None
                    
                    # Save to blacklist history
                    self._save_blacklist_history(email, reason, device_id)
                    self.save_accounts()
                    
                    self.logger.warning(
                        f"🚫 Account blacklisted: {email} | Reason: {reason} | Device: {device_id}"
                    )
                    return True
            return False
    
    # NEW METHOD 3: Release account lock
    def release_account(self, email: str, success: bool = False) -> bool:
        """
        Release account lock after login attempt
        
        Args:
            email: Account email to release
            success: Whether login was successful
            
        If success=True: Keep status=IN_USE, clear lock
        If success=False: Set status=AVAILABLE, clear lock, increment attempts
        """
        with self._lock:
            for account in self.accounts:
                if account.email == email:
                    if success:
                        # Keep assigned, just clear lock
                        account.locked_by_thread = None
                        account.locked_at = None
                    else:
                        # Return to pool
                        account.status = AccountStatus.AVAILABLE
                        account.locked_by_thread = None
                        account.locked_at = None
                        account.assigned_device = None
                        account.login_attempts += 1
                    
                    account.last_login_attempt = datetime.now()
                    self.save_accounts()
                    return True
            return False
    
    # NEW METHOD 4: Cleanup stale locks
    def _cleanup_stale_locks(self, timeout_minutes: int = 5) -> int:
        """
        Auto-unlock accounts with locks older than timeout
        
        Returns:
            Number of locks cleaned up
        """
        now = datetime.now()
        cleaned = 0
        
        for account in self.accounts:
            if account.locked_at:
                age = now - account.locked_at
                if age > timedelta(minutes=timeout_minutes):
                    self.logger.warning(
                        f"⚠️ Cleaning stale lock: {account.email} "
                        f"(locked {age.total_seconds():.0f}s ago)"
                    )
                    account.locked_by_thread = None
                    account.locked_at = None
                    account.status = AccountStatus.AVAILABLE
                    cleaned += 1
        
        if cleaned > 0:
            self.save_accounts()
        
        return cleaned
    
    # NEW METHOD 5: Get available count
    def get_available_account_count(self) -> int:
        """Get number of available accounts"""
        with self._lock:
            return len([acc for acc in self.accounts if acc.is_available()])
    
    # NEW METHOD 6: Get blacklisted accounts
    def get_blacklisted_accounts(self) -> List[GoogleAccount]:
        """Get all blacklisted accounts"""
        with self._lock:
            return [acc for acc in self.accounts if acc.is_blacklisted()]
    
    # NEW METHOD 7: Unblacklist account (manual recovery)
    def unblacklist_account(self, email: str) -> bool:
        """Manually unblacklist account (admin function)"""
        with self._lock:
            for account in self.accounts:
                if account.email == email and account.is_blacklisted():
                    account.status = AccountStatus.AVAILABLE
                    account.blacklisted_reason = None
                    account.blacklisted_at = None
                    account.login_attempts = 0
                    self.save_accounts()
                    
                    self.logger.info(f"✅ Account unblacklisted: {email}")
                    return True
            return False
    
    # NEW METHOD 8: Save blacklist history
    def _save_blacklist_history(self, email: str, reason: str, device_id: str):
        """Append to blacklist history in JSON"""
        try:
            # Load current data
            with open(self.accounts_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Add to history
            if 'blacklist_history' not in data:
                data['blacklist_history'] = []
            
            data['blacklist_history'].append({
                'email': email,
                'reason': reason,
                'detected_at': datetime.now().isoformat(),
                'device_id': device_id
            })
            
            # Save back
            with open(self.accounts_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            self.logger.error(f"Failed to save blacklist history: {e}")
```

---

## 🔄 Login Retry Orchestrator

### New Component

**File**: `src/youtube/login_retry_orchestrator.py` (NEW)

```python
"""
Google Login Retry Orchestrator with Account Rotation

Handles automatic retry with DIFFERENT accounts when 2FA is detected.
"""

import time
from dataclasses import dataclass
from typing import Optional
import threading

from src.youtube.account_manager import AccountManager, GoogleAccount
from src.youtube.natural_google_login import NaturalGoogleLogin
from src.recovery.quick_reset_youtube import YouTubeQuickReset
from src.setup.device_standardization import DeviceStandardization
from src.adapters.app_logger import AppLogger


@dataclass
class LoginResult:
    """Result of login attempt"""
    success: bool
    device_id: str
    account_email: Optional[str] = None
    error_message: Optional[str] = None
    twofa_challenge_type: Optional[str] = None
    attempts_made: int = 0
    accounts_tried: list = None
    total_time: float = 0.0
    
    def __post_init__(self):
        if self.accounts_tried is None:
            self.accounts_tried = []


class GoogleLoginRetryOrchestrator:
    """
    Orchestrates Google login with automatic retry using DIFFERENT accounts
    when 2FA is detected.
    
    Workflow:
    1. Get available account from pool
    2. Attempt login
    3. If 2FA detected:
       - Blacklist current account
       - Reset device
       - Get DIFFERENT account
       - Retry login
    4. Repeat until success or max attempts
    """
    
    def __init__(
        self,
        account_manager: AccountManager,
        max_attempts: int = 3,
        reset_on_2fa: bool = True
    ):
        self.account_manager = account_manager
        self.max_attempts = max_attempts
        self.reset_on_2fa = reset_on_2fa
        self.logger = AppLogger()
    
    def login_with_auto_retry(self, device_id: str) -> LoginResult:
        """
        Main entry point: Login with automatic account rotation on 2FA
        
        Args:
            device_id: Device serial number
            
        Returns:
            LoginResult with success/failure details
        """
        thread_id = threading.current_thread().name
        start_time = time.time()
        accounts_tried = []
        
        self.logger.info("=" * 80)
        self.logger.info(f"[LOGIN START] Device: {device_id} | Thread: {thread_id}")
        self.logger.info("=" * 80)
        
        for attempt in range(1, self.max_attempts + 1):
            self.logger.info(f"\n[ATTEMPT {attempt}/{self.max_attempts}]")
            
            # Get next available account
            account = self.account_manager.get_next_available_account(
                device_id=device_id,
                thread_id=thread_id
            )
            
            if not account:
                error_msg = "No available accounts. All accounts may be blacklisted or in use."
                self.logger.error(f"❌ {error_msg}")
                return LoginResult(
                    success=False,
                    device_id=device_id,
                    error_message=error_msg,
                    attempts_made=attempt - 1,
                    accounts_tried=accounts_tried,
                    total_time=time.time() - start_time
                )
            
            self.logger.info(f"📧 Selected account: {account.email}")
            accounts_tried.append(account.email)
            
            # Attempt login
            login_result = self._attempt_login(device_id, account)
            
            if login_result.success:
                # Success!                self.account_manager.release_account(account.email, success=True)
                total_time = time.time() - start_time
                
                self.logger.info("=" * 80)
                self.logger.info(f"✅ [LOGIN SUCCESS] Account: {account.email}")
                self.logger.info(f"⏱️  Total time: {total_time:.1f}s | Attempts: {attempt}")
                self.logger.info("=" * 80)
                
                return LoginResult(
                    success=True,
                    device_id=device_id,
                    account_email=account.email,
                    attempts_made=attempt,
                    accounts_tried=accounts_tried,
                    total_time=total_time
                )
            
            elif login_result.twofa_challenge_type:
                # 2FA detected - blacklist and try different account
                self._handle_2fa_detection(device_id, account, login_result.twofa_challenge_type)
                
                if self.reset_on_2fa and attempt < self.max_attempts:
                    self._reset_device(device_id)
                
                # Continue to next account (loop will get new one)
                continue
            
            else:
                # Other failure - release account and retry
                self.account_manager.release_account(account.email, success=False)
                
                if attempt < self.max_attempts:
                    self.logger.warning(f"⚠️ Login failed, will retry with different account...")
                    time.sleep(2)  # Brief delay before retry
        
        # Max attempts reached
        total_time = time.time() - start_time
        self.logger.error("=" * 80)
        self.logger.error(f"❌ [LOGIN FAILED] Max attempts reached ({self.max_attempts})")
        self.logger.error(f"📧 Accounts tried: {', '.join(accounts_tried)}")
        self.logger.error("=" * 80)
        
        return LoginResult(
            success=False,
            device_id=device_id,
            error_message=f"Max attempts ({self.max_attempts}) reached",
            attempts_made=self.max_attempts,
            accounts_tried=accounts_tried,
            total_time=total_time
        )
    
    def _attempt_login(
        self,
        device_id: str,
        account: GoogleAccount
    ) -> LoginResult:
        """
        Execute single login attempt
        
        Returns:
            LoginResult with success, 2fa detection, or failure
        """
        try:
            self.logger.info(f"🔐 Attempting login: {account.email}")
            
            # Initialize natural login
            login_system = NaturalGoogleLogin(device_id)
            
            # Execute login
            success = login_system.execute_natural_login(
                email=account.email,
                password=account.password
            )
            
            if not success:
                # Check if 2FA challenge
                challenge_type = login_system.detect_2fa_challenge()
                
                if challenge_type:
                    self.logger.warning(f"🔐 2FA Challenge detected: {challenge_type}")
                    return LoginResult(
                        success=False,
                        device_id=device_id,
                        account_email=account.email,
                        twofa_challenge_type=challenge_type,
                        attempts_made=1
                    )
                
                # Other failure
                return LoginResult(
                    success=False,
                    device_id=device_id,
                    account_email=account.email,
                    error_message="Login failed (non-2FA)",
                    attempts_made=1
                )
            
            # Success
            return LoginResult(
                success=True,
                device_id=device_id,
                account_email=account.email,
                attempts_made=1
            )
            
        except Exception as e:
            self.logger.error(f"❌ Login attempt error: {e}")
            return LoginResult(
                success=False,
                device_id=device_id,
                account_email=account.email,
                error_message=str(e),
                attempts_made=1
            )
    
    def _handle_2fa_detection(
        self,
        device_id: str,
        account: GoogleAccount,
        challenge_type: str
    ):
        """
        Handle 2FA detection: blacklist account and log
        """
        self.logger.warning("=" * 80)
        self.logger.warning(f"🚫 2FA DETECTED - Blacklisting account")
        self.logger.warning(f"📧 Account: {account.email}")
        self.logger.warning(f"🔐 Challenge type: {challenge_type}")
        self.logger.warning(f"📱 Device: {device_id}")
        self.logger.warning("=" * 80)
        
        # Blacklist account
        self.account_manager.blacklist_account(
            email=account.email,
            reason=f"2FA_{challenge_type}",
            device_id=device_id
        )
    
    def _reset_device(self, device_id: str) -> bool:
        """
        Reset device after 2FA detection
        
        Uses YouTubeQuickReset for fast reset (~20 seconds)
        """
        try:
            self.logger.info(f"\n🔄 Resetting device {device_id}...")
            
            reset_system = YouTubeQuickReset(device_id)
            result = reset_system.reset_youtube()
            
            if result.success:
                self.logger.info(
                    f"✅ Device reset successful ({result.total_time:.1f}s)"
                )
                return True
            else:
                self.logger.warning(
                    f"⚠️ Device reset failed: {result.error_message}"
                )
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Device reset error: {e}")
            return False
```

---

## 📊 Enhanced JSON Schema

### Updated config/google_accounts.json

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "Google Accounts with Pool Management",
  "version": "2.0.0",
  "accounts": [
    {
      "id": "account_001",
      "email": "account1@gmail.com",
      "password": "password123",
      "recovery_email": null,
      "phone": null,
      "notes": "Primary account",
      
      "status": "available",
      "assigned_device": null,
      "locked_by_thread": null,
      "locked_at": null,
      "last_login_attempt": null,
      "login_attempts": 0,
      "blacklisted_reason": null,
      "blacklisted_at": null
    },
    {
      "id": "account_002",
      "email": "account2@gmail.com",
      "password": "password456",
      "recovery_email": null,
      "phone": null,
      "notes": "Secondary account",
      
      "status": "available",
      "assigned_device": null,
      "locked_by_thread": null,
      "locked_at": null,
      "last_login_attempt": null,
      "login_attempts": 0,
      "blacklisted_reason": null,
      "blacklisted_at": null
    },
    {
      "id": "account_003",
      "email": "account3@gmail.com",
      "password": "password789",
      "recovery_email": null,
      "phone": null,
      "notes": "Backup account",
      
      "status": "2fa_detected",
      "assigned_device": null,
      "locked_by_thread": null,
      "locked_at": null,
      "last_login_attempt": "2025-11-04T10:25:00Z",
      "login_attempts": 1,
      "blacklisted_reason": "2FA_SMS_CODE",
      "blacklisted_at": "2025-11-04T10:25:30Z"
    }
  ],
  "device_assignments": {
    "988b19394652323039": {
      "current_account": "account1@gmail.com",
      "assigned_at": "2025-11-04T10:30:00Z",
      "login_status": "success",
      "last_verified": "2025-11-04T10:32:00Z"
    }
  },
  "blacklist_history": [
    {
      "email": "account3@gmail.com",
      "reason": "2FA_SMS_CODE",
      "detected_at": "2025-11-04T10:25:30Z",
      "device_id": "988b19394652323039"
    }
  ],
  "settings": {
    "max_retry_attempts": 3,
    "reset_on_2fa": true,
    "lock_timeout_minutes": 5,
    "auto_cleanup_stale_locks": true
  }
}
```

---

## 🔀 Workflow State Machine

### Visual Flow Diagram

```
START
  |
  v
[Get Next Available Account]
  |
  |---> No accounts available? ---> FAIL (No accounts)
  |
  v
[Lock Account for Device/Thread]
  |
  v
[Attempt Login with NaturalGoogleLogin]
  |
  |---> SUCCESS? 
  |       |
  |       v
  |     [Release Lock, Keep IN_USE]
  |       |
  |       v
  |     END (Success)
  |
  |---> 2FA DETECTED?
  |       |
  |       v
  |     [Blacklist Account]
  |       |
  |       v
  |     [Reset Device (~20s)]
  |       |
  |       v
  |     [Get DIFFERENT Account] ---> Loop back to Lock Account
  |
  |---> OTHER FAILURE?
  |       |
  |       v
  |     [Release Lock, Set AVAILABLE]
  |       |
  |       v
  |     [Increment login_attempts]
  |       |
  |       v
  |     [Get DIFFERENT Account] ---> Loop back to Lock Account
  |
  v
[Max Attempts Reached?]
  |
  v
FAIL (Max attempts)
```

---

## 📝 Implementation Phases

### Phase 1: Enhance GoogleAccount Data Model (30 minutes)

**File**: `src/youtube/account_manager.py`

**Tasks**:- [ ] Add `AccountStatus` enum with values: AVAILABLE, IN_USE, TWO_FA_DETECTED, BLACKLISTED, FAILED
- [ ] Add new fields to `GoogleAccount` dataclass:
  - `status: AccountStatus`
  - `assigned_device: Optional[str]`
  - `locked_by_thread: Optional[str]`
  - `locked_at: Optional[datetime]`
  - `last_login_attempt: Optional[datetime]`
  - `login_attempts: int`
  - `blacklisted_reason: Optional[str]`
  - `blacklisted_at: Optional[datetime]`
- [ ] Add `is_available()` method
- [ ] Add `is_blacklisted()` method
- [ ] Update `to_dict()` to handle new fields (enum → string, datetime → ISO string)
- [ ] Update `from_dict()` to parse new fields with defaults

---

### Phase 2: Implement Account Pool Management (60 minutes)

**File**: `src/youtube/account_manager.py`

**Tasks**:
- [ ] Add `self._lock = threading.Lock()` to `AccountManager.__init__`
- [ ] Implement `get_next_available_account(device_id, thread_id)`:
  - [ ] Call `_cleanup_stale_locks()` first
  - [ ] Filter accounts: `status == AVAILABLE` and `locked_by_thread == None`
  - [ ] Sort by `(login_attempts ASC, last_login_attempt ASC)`
  - [ ] Lock first available account
  - [ ] Update status to `IN_USE`
  - [ ] Save to JSON
  - [ ] Return account
- [ ] Implement `blacklist_account(email, reason, device_id)`:
  - [ ] Find account by email
  - [ ] Set `status = TWO_FA_DETECTED`
  - [ ] Set `blacklisted_reason` and `blacklisted_at`
  - [ ] Clear `locked_by_thread` and `assigned_device`
  - [ ] Call `_save_blacklist_history()`
  - [ ] Save accounts
- [ ] Implement `release_account(email, success)`:
  - [ ] If `success=True`: Keep `IN_USE`, clear lock only
  - [ ] If `success=False`: Set `AVAILABLE`, clear lock, increment `login_attempts`
  - [ ] Update `last_login_attempt`
  - [ ] Save accounts
- [ ] Implement `_cleanup_stale_locks(timeout_minutes=5)`:
  - [ ] Find accounts with `locked_at` older than timeout
  - [ ] Clear locks and set `status = AVAILABLE`
  - [ ] Return count of cleaned locks
- [ ] Implement `get_available_account_count()`:
  - [ ] Count accounts where `is_available() == True`
- [ ] Implement `get_blacklisted_accounts()`:
  - [ ] Return list of accounts where `is_blacklisted() == True`
- [ ] Implement `unblacklist_account(email)`:
  - [ ] Find blacklisted account
  - [ ] Reset to `AVAILABLE` status
  - [ ] Clear blacklist fields
  - [ ] Reset `login_attempts` to 0
- [ ] Implement `_save_blacklist_history(email, reason, device_id)`:
  - [ ] Load current JSON
  - [ ] Append to `blacklist_history` array
  - [ ] Save back to JSON

---

### Phase 3: Update JSON Schema & Persistence (30 minutes)

**Files**: `config/google_accounts.json`, `src/youtube/account_manager.py`

**Tasks**:
- [ ] Update `google_accounts.json` structure:
  - [ ] Add new account fields with default values
  - [ ] Add `device_assignments` section
  - [ ] Add `blacklist_history` array
  - [ ] Add `settings` section with:
    - `max_retry_attempts: 3`
    - `reset_on_2fa: true`
    - `lock_timeout_minutes: 5`
- [ ] Update `AccountManager._load_from_file()`:
  - [ ] Handle missing new fields with defaults
  - [ ] Parse enum strings to `AccountStatus`
  - [ ] Parse ISO datetime strings to `datetime` objects
- [ ] Update `AccountManager.save_accounts()`:
  - [ ] Preserve `device_assignments` section
  - [ ] Preserve `blacklist_history` array
  - [ ] Preserve `settings` section
  - [ ] Convert new fields to JSON-serializable format
- [ ] Add `save_device_assignment(device_id, account_email)`:
  - [ ] Update `device_assignments` in JSON
  - [ ] Include assignment timestamp and status

---

### Phase 4: Create Login Retry Orchestrator (90 minutes)

**File**: `src/youtube/login_retry_orchestrator.py` (NEW)

**Tasks**:
- [ ] Create `LoginResult` dataclass:
  - [ ] Fields: `success`, `device_id`, `account_email`, `error_message`
  - [ ] Fields: `twofa_challenge_type`, `attempts_made`, `accounts_tried`, `total_time`
- [ ] Create `GoogleLoginRetryOrchestrator` class:
  - [ ] Constructor: `__init__(account_manager, max_attempts, reset_on_2fa)`
  - [ ] Add `self.logger = AppLogger()`
- [ ] Implement `login_with_auto_retry(device_id)`:
  - [ ] Get thread ID: `threading.current_thread().name`
  - [ ] Loop for `max_attempts` times:
    - [ ] Call `account_manager.get_next_available_account()`
    - [ ] If no account available: Return error
    - [ ] Call `_attempt_login(device_id, account)`
    - [ ] If success: Release account, return success
    - [ ] If 2FA: Call `_handle_2fa_detection()`, reset device, continue
    - [ ] If failure: Release account, continue
  - [ ] If max attempts: Return failure with details
- [ ] Implement `_attempt_login(device_id, account)`:
  - [ ] Initialize `NaturalGoogleLogin(device_id)`
  - [ ] Call `execute_natural_login(email, password)`
  - [ ] If failed: Call `detect_2fa_challenge()`
  - [ ] Return `LoginResult` with appropriate fields
- [ ] Implement `_handle_2fa_detection(device_id, account, challenge_type)`:
  - [ ] Log warning with account and challenge type
  - [ ] Call `account_manager.blacklist_account()`
- [ ] Implement `_reset_device(device_id)`:
  - [ ] Initialize `YouTubeQuickReset(device_id)`
  - [ ] Call `reset_youtube()`
  - [ ] Log result (success/failure with timing)
  - [ ] Return boolean success

---

### Phase 5: Integration with Existing Components (45 minutes)

**File**: `src/youtube/natural_google_login.py`

**Tasks**:
- [ ] Verify `detect_2fa_challenge()` is standalone callable
- [ ] Ensure it returns: `"SMS_CODE"`, `"AUTHENTICATOR"`, `"EMAIL_VERIFY"`, `"PHONE_VERIFY"`, or `None`
- [ ] Test `execute_natural_login()` return value consistency
- [ ] Add any missing error handling for edge cases

---

### Phase 6: Create Test Suite (60 minutes)

**File**: `tests/youtube/test_login_retry_orchestrator.py` (NEW)

**Tasks**:
- [ ] Create mock classes:
  - [ ] `MockAccountManager`
  - [ ] `MockNaturalGoogleLogin`
  - [ ] `MockYouTubeQuickReset`
- [ ] Test: `test_successful_login_first_attempt()`:
  - [ ] Mock successful login on first try
  - [ ] Verify account released with success=True
  - [ ] Verify no blacklisting
- [ ] Test: `test_2fa_detection_blacklist_and_retry()`:
  - [ ] Mock 2FA on first account
  - [ ] Verify blacklist called
  - [ ] Verify reset called
  - [ ] Verify different account used for retry
- [ ] Test: `test_no_available_accounts()`:
  - [ ] Mock empty account pool
  - [ ] Verify error returned immediately
- [ ] Test: `test_max_attempts_reached()`:
  - [ ] Mock failures on all attempts
  - [ ] Verify max attempts error returned
  - [ ] Verify all accounts tried list
- [ ] Test: `test_thread_safety_concurrent_devices()`:
  - [ ] Spawn 3 threads with different device IDs
  - [ ] Verify each gets unique account
  - [ ] Verify no account collision
- [ ] Test: `test_stale_lock_cleanup()`:
  - [ ] Mock old locked account (6 minutes ago)
  - [ ] Call `_cleanup_stale_locks()`
  - [ ] Verify lock released

---

### Phase 7: GUI Integration (30 minutes)

**File**: `gui/youtube_login_panel.py`

**Tasks**:
- [ ] Import `GoogleLoginRetryOrchestrator`
- [ ] Replace current login logic in button handler:
  - [ ] Initialize orchestrator with `AccountManager`
  - [ ] Call `orchestrator.login_with_auto_retry(device_id)`
  - [ ] Display result in GUI
- [ ] Add UI section: "Account Pool Status":
  - [ ] Show available account count
  - [ ] Show blacklisted accounts list
  - [ ] Add "Unblacklist" button for admin
- [ ] Add progress indicators:
  - [ ] Show current attempt number (1/3, 2/3, etc.)
  - [ ] Show current account being tried
  - [ ] Show 2FA detection events in log

---

### Phase 8: Documentation (20 minutes)

**File**: `docs/guides/GOOGLE_LOGIN_RETRY_WORKFLOW.md` (NEW)

**Tasks**:
- [ ] Document account pool architecture
- [ ] Document workflow state machine with diagram
- [ ] Document thread safety mechanisms
- [ ] Provide example usage code:
  ```python
  # Example usage
  account_manager = AccountManager()
  orchestrator = GoogleLoginRetryOrchestrator(account_manager)
  result = orchestrator.login_with_auto_retry("988b19394652323039")
  
  if result.success:
      print(f"✅ Logged in with: {result.account_email}")
  else:
      print(f"❌ Failed after {result.attempts_made} attempts")
      print(f"Accounts tried: {result.accounts_tried}")
  ```
- [ ] Document JSON schema changes
- [ ] Document edge cases and error handling

---

## ⚠️ Edge Cases & Error Handling

### 1. No Available Accounts
**Scenario**: All accounts are blacklisted or in use  
**Handling**:
- Return clear error: `"No available accounts. All accounts have 2FA or are in use."`
- Log to GUI with actionable message
- Suggest adding more accounts or unblacklisting

### 2. Lock Timeout
**Scenario**: Device crashes during login, lock never released  
**Handling**:
- `cleanup_stale_locks()` runs automatically before each `get_next_available_account()`
- Default timeout: 5 minutes
- Logs warning when cleaning stale locks

### 3. Concurrent Device Operations
**Scenario**: 16 devices login simultaneously  
**Handling**:
- `threading.Lock()` ensures atomic account selection
- Each device gets unique account (no collision)
- Thread ID tracked in `locked_by_thread`

### 4. Device Reset Failure
**Scenario**: `YouTubeQuickReset.reset_youtube()` fails  
**Handling**:
- Log warning, continue to next account anyway
- Don't retry same account even if reset failed
- Blacklisting already done, safe to proceed

### 5. Account Pool Exhaustion
**Scenario**: 3 accounts available, but 16 devices need login  
**Handling**:
- Return error immediately if no account available
- GUI shows: "Waiting for available account..."
- OR: Queue devices and retry periodically

### 6. Persistence Failure
**Scenario**: `google_accounts.json` write fails during blacklist  
**Handling**:
- Log error but continue operation (in-memory state updated)
- Attempt retry write after 1 second
- If still fails: Alert user, continue anyway

### 7. 2FA False Positive
**Scenario**: `detect_2fa_challenge()` misdetects 2FA  
**Handling**:
- Add manual `unblacklist_account()` function in GUI
- Admin can reset account status to `AVAILABLE`
- Resets `login_attempts` to 0

### 8. Thread ID Collision
**Scenario**: Two threads have same name  
**Handling**:
- Use `f"{thread_name}_{timestamp}"` for unique ID
- Include device_id in thread name for clarity

---

## 📊 Success Metrics

### Performance Targets
- **Account selection**: < 50ms (with lock)
- **Device reset**: ~20 seconds (YouTubeQuickReset)
- **Single login attempt**: 30-60 seconds (natural login)
- **Total workflow (3 attempts)**: < 3 minutes

### Reliability Targets
- **Thread safety**: 100% (no account collisions)
- **Persistence**: 99% (graceful degradation on write failure)
- **2FA detection accuracy**: > 95% (with manual override)

---

## 🚀 Deployment Checklist

### Before Deployment
- [ ] All unit tests pass (Phase 6)
- [ ] Manual testing with real devices (minimum 3 devices, 5 accounts)
- [ ] Test scenarios:
  - [ ] Successful login on first attempt
  - [ ] 2FA detected, retry with different account succeeds
  - [ ] All accounts blacklisted (error handling)
  - [ ] Concurrent devices (thread safety)
  - [ ] Stale lock cleanup
- [ ] GUI integration tested
- [ ] Documentation complete

### Deployment Steps
1. **Backup current `google_accounts.json`**
2. **Deploy Phase 1-2** (account_manager.py enhancements)
3. **Test account pool operations** (get, lock, blacklist, release)
4. **Update `google_accounts.json`** with new schema
5. **Deploy Phase 4** (login_retry_orchestrator.py)
6. **Test workflow** with mock and real devices
7. **Deploy Phase 7** (GUI integration)
8. **Monitor production** for 24 hours
9. **Document lessons learned**

---

## 📈 Future Enhancements

### Post-MVP Improvements
1. **Account Health Monitoring**:
   - Track success rate per account
   - Auto-rotate accounts based on performance
   - Alert when account needs attention

2. **Dynamic Account Pool**:
   - Add accounts via GUI without restart
   - Import accounts from CSV
   - Bulk account management

3. **Advanced 2FA Handling**:
   - Integrate with 2FA token generator (TOTP)
   - SMS code automation (via Twilio API)
   - Email verification automation

4. **Distributed Account Pool**:
   - Redis-based account pool for multi-machine setups
   - Centralized account management server
   - Real-time sync across machines

5. **Analytics Dashboard**:
   - Account usage statistics
   - 2FA detection trends
   - Device-to-account mapping visualization

---

## 📞 Support & Troubleshooting

### Common Issues

**Issue**: "No available accounts" error  
**Solution**: Check `get_blacklisted_accounts()`, unblacklist if needed, or add more accounts

**Issue**: Account always blacklisted  
**Solution**: Verify 2FA detection logic, check UI dumps for false positives

**Issue**: Device login hangs  
**Solution**: Check for stale locks, verify network connectivity, check device status

**Issue**: Thread collision (same account to 2 devices)  
**Solution**: Verify `threading.Lock()` is used, check thread IDs in logs

---

## ✅ Implementation Summary

### Total Estimated Time: **6 hours**

| Phase | Time | Complexity |
|-------|------|------------|
| 1. Data Model | 30 min | Low |
| 2. Account Pool | 60 min | Medium |
| 3. JSON Schema | 30 min | Low |
| 4. Orchestrator | 90 min | High |
| 5. Integration | 45 min | Medium |
| 6. Testing | 60 min | Medium |
| 7. GUI | 30 min | Low |
| 8. Documentation | 20 min | Low |

### Files Modified: **3**
- `src/youtube/account_manager.py` (major changes)
- `src/youtube/natural_google_login.py` (verification only)
- `gui/youtube_login_panel.py` (integration)

### Files Created: **3**
- `src/youtube/login_retry_orchestrator.py` (core workflow)
- `tests/youtube/test_login_retry_orchestrator.py` (test suite)
- `docs/guides/GOOGLE_LOGIN_RETRY_WORKFLOW.md` (documentation)

---

## 🎯 Next Steps

1. **Review this plan** with stakeholders
2. **Get approval** on architecture decisions
3. **Begin Phase 1** (data model enhancement)
4. **Incremental testing** after each phase
5. **Deploy to production** after Phase 7

---

**Plan Status**: ✅ COMPLETE - Ready for Implementation  
**Date**: 2025-11-04  
**Version**: 2.0