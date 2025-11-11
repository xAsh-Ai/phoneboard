# Account Pool Integration Architecture

**Document Version:** 1.0
**Date:** 2025-11-04
**Status:** Design Specification

---

## Executive Summary

This document specifies the architecture for integrating PhoneBoard's YouTube account pool (`src/youtube/account_manager.py`) with the core pipeline's task execution system (`src/core/device_agent.py`). The design bridges the gap between CSV-based `accountId` strings and real `GoogleAccount` credentials through a new `AccountAssignmentManager` that handles runtime account allocation, thread-safe rotation, and pool exhaustion gracefully.

**Key Goals:**
- Runtime account assignment at execution time (not batch time)
- Thread-safe account rotation across 16 concurrent devices
- Graceful pool exhaustion handling with queuing and alerts
- Real-time pool monitoring and metrics collection
- Support for multiple assignment strategies

---

## Problem Analysis

### Current State

**Two Disconnected Systems:**

1. **YouTube Account Pool** (`src/youtube/account_manager.py`)
   - `AccountManager` class with 430 lines
   - Thread-safe account rotation with `threading.Lock`
   - Blacklist management for 2FA-failed accounts
   - Methods: `get_next_available_account()`, `release_account()`, `blacklist_account()`
   - State: `available`, `in_use`, `blacklisted`, `failed`

2. **Core Pipeline** (`src/core/`)
   - `TaskBatcher` groups tasks by CSV `accountId` (line 106-115)
   - `DeviceAgent.run_once()` executes tasks with `.account_id` string (line 45)
   - No connection to real `GoogleAccount` credentials

**The Gap:**
```python
# Task object has account_id as string from CSV
task = Task(account_id="account_1", ...)  # From CSV

# But executors need real GoogleAccount
account = GoogleAccount(email="real@gmail.com", password="secret123")
```

### Constraints

- **16 concurrent devices** executing in parallel
- **Thread-safe** operations required
- **Pool exhaustion** must be handled gracefully (queue, alert, reject)
- **No batch-time allocation** (must be runtime for flexibility)
- **Maintain existing CSV format** (minimal user impact)

---

## Architecture Design

### Component Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         Core Pipeline                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────┐    ┌──────────────────┐   ┌───────────────┐  │
│  │ TaskBatcher  │───▶│ InMemoryTaskAPI  │──▶│ DeviceAgent   │  │
│  │              │    │                  │   │ (16 threads)  │  │
│  │ Groups by    │    │ Device queues    │   │               │  │
│  │ CSV account  │    │                  │   │ run_once()    │  │
│  └──────────────┘    └──────────────────┘   └───────┬───────┘  │
│                                                       │          │
│                                                       ▼          │
│                      ┌────────────────────────────────────────┐ │
│                      │  AccountAssignmentManager (NEW)        │ │
│                      │  - assign_account(task) -> Account     │ │
│                      │  - release_account(account, result)    │ │
│                      │  - get_pool_status() -> PoolMetrics    │ │
│                      └───────────────┬────────────────────────┘ │
│                                      │                           │
└──────────────────────────────────────┼───────────────────────────┘
                                       │
                                       ▼
                      ┌────────────────────────────────┐
                      │  AccountManager (Existing)     │
                      │  - get_next_available_account()│
                      │  - release_account()           │
                      │  - blacklist_account()         │
                      │  Thread-safe with Lock         │
                      └────────────────────────────────┘
                                       │
                                       ▼
                      ┌────────────────────────────────┐
                      │  config/google_accounts.json   │
                      │  Real credentials storage      │
                      └────────────────────────────────┘
```

---

## Class Design: AccountAssignmentManager

### 1. Class Definition

**File:** `src/core/account_assignment_manager.py` (NEW)

```python
from __future__ import annotations
import time
import threading
from typing import Optional, Dict, List
from dataclasses import dataclass
from enum import Enum
from collections import deque

from src.youtube.account_manager import AccountManager, GoogleAccount
from src.domain_models import Task, ExecResult
from src.ports import LoggerPort


class AssignmentStrategy(Enum):
    """Account assignment strategies"""
    DIRECT_MAPPING = "direct"      # CSV accountId -> exact email match
    ROUND_ROBIN = "round_robin"    # Rotate through available accounts
    DEVICE_AFFINITY = "affinity"   # Prefer same account per device
    LEAST_USED = "least_used"      # Assign least-used account first


class PoolExhaustionPolicy(Enum):
    """Actions when account pool exhausted"""
    QUEUE = "queue"       # Queue task until account available
    REJECT = "reject"     # Return error immediately
    WAIT = "wait"         # Block until account available (with timeout)
    ALERT = "alert"       # Send alert and queue


@dataclass
class PoolMetrics:
    """Real-time pool status"""
    total_accounts: int
    available: int
    in_use: int
    blacklisted: int
    failed: int
    utilization_percent: float
    waiting_tasks: int
    assignment_history: Dict[str, int]  # email -> usage count


@dataclass
class AssignmentRecord:
    """Track account assignments"""
    task_id: str
    account_email: str
    device_id: str
    assigned_at: float
    released_at: Optional[float] = None
    success: Optional[bool] = None


class AccountAssignmentManager:
    """
    Bridge between CSV accountId and real GoogleAccount credentials.
    Handles runtime account assignment with thread-safe rotation.
    """

    def __init__(
        self,
        account_manager: AccountManager,
        logger: LoggerPort,
        strategy: AssignmentStrategy = AssignmentStrategy.ROUND_ROBIN,
        exhaustion_policy: PoolExhaustionPolicy = PoolExhaustionPolicy.QUEUE,
        low_pool_threshold: float = 0.2,  # Alert when <20% available
        wait_timeout: int = 60  # Seconds to wait for account
    ):
        self.account_manager = account_manager
        self.logger = logger
        self.strategy = strategy
        self.exhaustion_policy = exhaustion_policy
        self.low_pool_threshold = low_pool_threshold
        self.wait_timeout = wait_timeout

        # Thread-safe state management
        self._lock = threading.Lock()
        self._waiting_tasks: deque[Task] = deque()  # Queue for waiting tasks
        self._assignments: Dict[str, GoogleAccount] = {}  # task_id -> account
        self._history: List[AssignmentRecord] = []
        self._usage_counts: Dict[str, int] = {}  # email -> count

        # Alerts
        self._low_pool_alerted = False
        self._exhaustion_alerted = False

    def assign_account(
        self,
        task: Task,
        device_id: str
    ) -> Optional[GoogleAccount]:
        """
        Assign a GoogleAccount for task execution.

        Args:
            task: Task to execute
            device_id: Device executing the task

        Returns:
            GoogleAccount if available, None if pool exhausted

        Raises:
            PoolExhaustionError: If exhaustion_policy is REJECT
        """
        with self._lock:
            # Check pool status first
            metrics = self._get_pool_metrics_unsafe()

            # Alert if low pool
            if metrics.utilization_percent > (1 - self.low_pool_threshold):
                if not self._low_pool_alerted:
                    self._alert_low_pool(metrics)
                    self._low_pool_alerted = True

            # Get account based on strategy
            account = self._get_account_by_strategy(task, device_id)

            if account is None:
                # Pool exhausted
                return self._handle_pool_exhaustion(task, device_id, metrics)

            # Record assignment
            self._assignments[task.id] = account
            self._usage_counts[account.email] = self._usage_counts.get(account.email, 0) + 1

            record = AssignmentRecord(
                task_id=task.id,
                account_email=account.email,
                device_id=device_id,
                assigned_at=time.time()
            )
            self._history.append(record)

            self.logger.info(
                f"Assigned account {account.email} to task {task.id} "
                f"on device {device_id} (strategy: {self.strategy.value})"
            )

            # Reset low pool alert if recovered
            if metrics.available > metrics.total_accounts * 0.3:
                self._low_pool_alerted = False

            return account

    def release_account(
        self,
        task_id: str,
        result: ExecResult
    ) -> bool:
        """
        Release account after task execution.

        Args:
            task_id: Task ID
            result: Execution result

        Returns:
            True if released successfully
        """
        with self._lock:
            account = self._assignments.get(task_id)

            if account is None:
                self.logger.warn(f"No account assigned to task {task_id}")
                return False

            # Release in AccountManager
            if result.fatal and "2FA" in str(result.reason):
                # Blacklist account on 2FA detection
                self.account_manager.blacklist_account(
                    account.email,
                    reason=f"2FA_{result.reason}",
                    device_id=account.last_used_device
                )
            else:
                # Normal release
                self.account_manager.release_account(
                    account.email,
                    success=result.success,
                    mark_as_failed=result.fatal
                )

            # Update assignment record
            for record in self._history:
                if record.task_id == task_id and record.released_at is None:
                    record.released_at = time.time()
                    record.success = result.success
                    break

            # Remove from active assignments
            del self._assignments[task_id]

            self.logger.info(
                f"Released account {account.email} from task {task_id} "
                f"(success: {result.success})"
            )

            # Process waiting queue if any
            if self.exhaustion_policy in [PoolExhaustionPolicy.QUEUE, PoolExhaustionPolicy.ALERT]:
                if len(self._waiting_tasks) > 0:
                    self.logger.info(f"Processing {len(self._waiting_tasks)} waiting tasks")

            return True

    def get_pool_status(self) -> PoolMetrics:
        """Get real-time pool metrics"""
        with self._lock:
            return self._get_pool_metrics_unsafe()

    def _get_pool_metrics_unsafe(self) -> PoolMetrics:
        """Get metrics without acquiring lock (internal use)"""
        accounts = self.account_manager.get_all_accounts()

        total = len(accounts)
        available = sum(1 for a in accounts if a.is_available())
        in_use = sum(1 for a in accounts if a.status == "in_use")
        blacklisted = sum(1 for a in accounts if a.is_blacklisted())
        failed = sum(1 for a in accounts if a.status == "failed")

        utilization = (in_use / total) if total > 0 else 0.0

        return PoolMetrics(
            total_accounts=total,
            available=available,
            in_use=in_use,
            blacklisted=blacklisted,
            failed=failed,
            utilization_percent=utilization,
            waiting_tasks=len(self._waiting_tasks),
            assignment_history=self._usage_counts.copy()
        )

    def _get_account_by_strategy(
        self,
        task: Task,
        device_id: str
    ) -> Optional[GoogleAccount]:
        """Get account based on configured strategy"""

        if self.strategy == AssignmentStrategy.DIRECT_MAPPING:
            return self._direct_mapping(task.account_id)

        elif self.strategy == AssignmentStrategy.ROUND_ROBIN:
            return self._round_robin(device_id)

        elif self.strategy == AssignmentStrategy.DEVICE_AFFINITY:
            return self._device_affinity(device_id)

        elif self.strategy == AssignmentStrategy.LEAST_USED:
            return self._least_used()

        else:
            self.logger.error(f"Unknown strategy: {self.strategy}")
            return self._round_robin(device_id)  # Fallback

    def _direct_mapping(self, csv_account_id: str) -> Optional[GoogleAccount]:
        """
        Strategy: Direct mapping from CSV accountId to email.

        CSV format: accountId could be:
        - "account1@gmail.com" (direct email)
        - "account_1" (suffix number matches account index)
        """
        accounts = self.account_manager.get_all_accounts()

        # Try exact email match first
        for account in accounts:
            if account.email == csv_account_id and account.is_available():
                return self.account_manager.get_next_available_account(
                    device_id=account.last_used_device or "unknown",
                    thread_id=threading.current_thread().name
                )

        # Try suffix number match (e.g., "account_1" -> first account)
        if "_" in csv_account_id:
            try:
                suffix = csv_account_id.split("_")[-1]
                index = int(suffix) - 1  # 1-indexed to 0-indexed

                if 0 <= index < len(accounts):
                    target_account = accounts[index]
                    if target_account.is_available():
                        return self.account_manager.get_next_available_account(
                            device_id=target_account.last_used_device or "unknown",
                            thread_id=threading.current_thread().name
                        )
            except (ValueError, IndexError):
                pass

        # Fallback: use any available account
        return self.account_manager.get_next_available_account(
            device_id="fallback",
            thread_id=threading.current_thread().name
        )

    def _round_robin(self, device_id: str) -> Optional[GoogleAccount]:
        """Strategy: Simple round-robin through available accounts"""
        return self.account_manager.get_next_available_account(
            device_id=device_id,
            thread_id=threading.current_thread().name
        )

    def _device_affinity(self, device_id: str) -> Optional[GoogleAccount]:
        """
        Strategy: Prefer same account per device.
        Check if device has a previously assigned account.
        """
        # Check device's last used account
        for account in self.account_manager.get_all_accounts():
            if account.last_used_device == device_id and account.is_available():
                return self.account_manager.get_next_available_account(
                    device_id=device_id,
                    thread_id=threading.current_thread().name
                )

        # No affinity found, use round-robin
        return self._round_robin(device_id)

    def _least_used(self) -> Optional[GoogleAccount]:
        """Strategy: Assign least-used account to balance load"""
        accounts = self.account_manager.get_all_accounts()
        available_accounts = [a for a in accounts if a.is_available()]

        if not available_accounts:
            return None

        # Find account with lowest usage count
        least_used = min(
            available_accounts,
            key=lambda a: self._usage_counts.get(a.email, 0)
        )

        return self.account_manager.get_next_available_account(
            device_id=least_used.last_used_device or "least_used",
            thread_id=threading.current_thread().name
        )

    def _handle_pool_exhaustion(
        self,
        task: Task,
        device_id: str,
        metrics: PoolMetrics
    ) -> Optional[GoogleAccount]:
        """Handle pool exhaustion based on policy"""

        if not self._exhaustion_alerted:
            self._alert_pool_exhaustion(metrics)
            self._exhaustion_alerted = True

        if self.exhaustion_policy == PoolExhaustionPolicy.REJECT:
            self.logger.error(
                f"Pool exhausted, rejecting task {task.id} on device {device_id}"
            )
            return None

        elif self.exhaustion_policy in [PoolExhaustionPolicy.QUEUE, PoolExhaustionPolicy.ALERT]:
            self.logger.warn(
                f"Pool exhausted, queueing task {task.id} "
                f"(queue size: {len(self._waiting_tasks)})"
            )
            self._waiting_tasks.append(task)
            return None

        elif self.exhaustion_policy == PoolExhaustionPolicy.WAIT:
            self.logger.warn(
                f"Pool exhausted, waiting {self.wait_timeout}s for account "
                f"(task: {task.id})"
            )
            # Release lock temporarily and wait
            self._lock.release()
            time.sleep(self.wait_timeout)
            self._lock.acquire()

            # Retry after wait
            return self._get_account_by_strategy(task, device_id)

        return None

    def _alert_low_pool(self, metrics: PoolMetrics):
        """Send alert when pool is running low"""
        self.logger.warn(
            f"⚠️ LOW ACCOUNT POOL: {metrics.available}/{metrics.total_accounts} "
            f"available ({metrics.utilization_percent*100:.1f}% utilization)"
        )

    def _alert_pool_exhaustion(self, metrics: PoolMetrics):
        """Send alert when pool is exhausted"""
        self.logger.error(
            f"🚨 ACCOUNT POOL EXHAUSTED: 0/{metrics.total_accounts} available, "
            f"{metrics.in_use} in use, {metrics.blacklisted} blacklisted"
        )

    def get_assignment_stats(self) -> Dict[str, any]:
        """Get detailed assignment statistics"""
        with self._lock:
            total_assignments = len(self._history)
            successful = sum(1 for r in self._history if r.success is True)
            failed = sum(1 for r in self._history if r.success is False)
            pending = sum(1 for r in self._history if r.released_at is None)

            avg_duration = 0.0
            if total_assignments > 0:
                durations = [
                    r.released_at - r.assigned_at
                    for r in self._history
                    if r.released_at is not None
                ]
                if durations:
                    avg_duration = sum(durations) / len(durations)

            return {
                "total_assignments": total_assignments,
                "successful": successful,
                "failed": failed,
                "pending": pending,
                "success_rate": successful / total_assignments if total_assignments > 0 else 0,
                "avg_duration_seconds": avg_duration,
                "usage_by_account": self._usage_counts.copy(),
                "waiting_tasks": len(self._waiting_tasks)
            }
```

---

## Integration Points

### 2. Modified DeviceAgent Flow

**File:** `src/core/device_agent.py` (MODIFY)

**Current `run_once()` method:**
```python
def run_once(self) -> bool:
    task: Optional[Task] = self.api.get_next(self.device_id)
    if not task:
        self.logger.info(f"[{self.device_id}] No task")
        return False

    self.logger.info(f"[{self.device_id}] Executing task {task.id} ({task.mode.name})")
    self.net.apply_vpn(self.device_id)
    self.net.enforce_cooldown(task.account_id)  # ❌ Uses CSV account_id string

    # ... retry loop ...
    result = self._execute(task)
    # ...
```

**New `run_once()` method with account assignment:**
```python
def run_once(self) -> bool:
    task: Optional[Task] = self.api.get_next(self.device_id)
    if not task:
        self.logger.info(f"[{self.device_id}] No task")
        return False

    self.logger.info(f"[{self.device_id}] Executing task {task.id} ({task.mode.name})")

    # NEW: Acquire account from pool
    account = self.account_assigner.assign_account(task, self.device_id)

    if account is None:
        # Pool exhausted - handle based on policy
        self.logger.error(f"[{self.device_id}] Cannot assign account for task {task.id}")
        result = ExecResult(
            success=False,
            fatal=False,  # Not fatal, can retry later
            reason=ReasonCode.ACCOUNT_COOLDOWN,
            extra={"error": "Account pool exhausted"}
        )
        self.api.post_finish(task.id, result)
        return False

    # Store account in task context for executor access
    task.payload['_assigned_account'] = account

    try:
        self.net.apply_vpn(self.device_id)
        self.net.enforce_cooldown(account.email)  # ✅ Use real account email

        attempt = 0
        result: ExecResult

        while True:
            attempt += 1
            result = self._execute(task, account)  # Pass account to executors
            result.attempts = attempt
            result = self.classifier.classify(result)

            if result.success or result.fatal or not self.retry.should_retry(result):
                break

            backoff = self.retry.backoff_seconds(attempt)
            self.logger.warn(f"[{self.device_id}] Retry in {backoff}s (attempt={attempt})")
            time.sleep(backoff)

        self.api.post_finish(task.id, result)

    finally:
        # NEW: Always release account (even on exception)
        self.account_assigner.release_account(task.id, result)

    return True


def _execute(self, task: Task, account: GoogleAccount) -> ExecResult:
    """Execute task with assigned account"""
    if task.mode == TaskMode.COMMENT:
        return self.commenter.post_comment(
            task.video_id,
            task.payload.get("comment", ""),
            account=account  # Pass account to executor
        )
    elif task.mode == TaskMode.REPLY_ALL:
        return self.reply_all.reply_all(
            task.video_id,
            task.payload.get("reply", ""),
            account=account
        )
    elif task.mode == TaskMode.REPLY_TARGETED:
        return self.reply_target.reply_target(
            task.video_id,
            task.payload.get("matcher", {}),
            task.payload.get("reply", ""),
            account=account
        )
    else:
        return ExecResult(success=False, fatal=True, reason=ReasonCode.UNKNOWN)
```

**Constructor changes:**
```python
def __init__(
    self,
    device_id: str,
    api: TaskAPIClient,
    logger: LoggerPort,
    commenter: CommentExecutor,
    reply_all: ReplyAllExecutor,
    reply_target: ReplyTargetExecutor,
    retry: RetryPolicyPort,
    net: NetworkPolicyPort,
    classifier: ResultClassifierPort,
    account_assigner: AccountAssignmentManager  # NEW parameter
):
    # ... existing assignments ...
    self.account_assigner = account_assigner
```

### 3. Executor Interface Update

**File:** `src/ports.py` (MODIFY)

Add `account` parameter to executor protocols:

```python
class CommentExecutor(Protocol):
    def post_comment(
        self,
        video_id: str,
        text: str,
        account: Optional[GoogleAccount] = None  # NEW
    ) -> ExecResult: ...


class ReplyAllExecutor(Protocol):
    def reply_all(
        self,
        video_id: str,
        text: str,
        account: Optional[GoogleAccount] = None  # NEW
    ) -> ExecResult: ...


class ReplyTargetExecutor(Protocol):
    def reply_target(
        self,
        video_id: str,
        matcher: Dict,
        text: str,
        account: Optional[GoogleAccount] = None  # NEW
    ) -> ExecResult: ...
```

### 4. Orchestrator Initialization

**File:** `src/core/orchestrator.py` (MODIFY)

Initialize `AccountAssignmentManager` and inject into `DeviceAgent`:

```python
from src.youtube.account_manager import AccountManager
from src.core.account_assignment_manager import (
    AccountAssignmentManager,
    AssignmentStrategy,
    PoolExhaustionPolicy
)

class Orchestrator:
    def __init__(self, config: Config):
        # ... existing initialization ...

        # NEW: Initialize account management
        self.account_manager = AccountManager(
            accounts_file=config.accounts_file
        )

        self.account_assigner = AccountAssignmentManager(
            account_manager=self.account_manager,
            logger=self.logger,
            strategy=AssignmentStrategy.ROUND_ROBIN,  # Configurable
            exhaustion_policy=PoolExhaustionPolicy.QUEUE,  # Configurable
            low_pool_threshold=0.2,  # Alert at <20% available
            wait_timeout=60
        )

    def run(self):
        # ... preprocessing, batching ...

        # Create device agents with account assigner
        agents = []
        for device_id in device_ids:
            agent = DeviceAgent(
                device_id=device_id,
                api=self.task_api_client,
                logger=self.logger,
                commenter=self.comment_executor,
                reply_all=self.reply_all_executor,
                reply_target=self.reply_target_executor,
                retry=self.retry_policy,
                net=self.network_policy,
                classifier=self.result_classifier,
                account_assigner=self.account_assigner  # NEW
            )
            agents.append(agent)

        # ... execute agents ...
```

---

## Configuration Schema

### 5. Configuration File

**File:** `config/account_assignment.yml` (NEW)

```yaml
# Account Assignment Configuration

# Assignment strategy
# Options: direct, round_robin, affinity, least_used
strategy: round_robin

# Pool exhaustion policy
# Options: queue, reject, wait, alert
exhaustion_policy: queue

# Alert thresholds
low_pool_threshold: 0.2  # Alert when <20% available
exhaustion_alert_enabled: true

# Wait policy settings (if exhaustion_policy = wait)
wait_timeout: 60  # seconds

# Direct mapping configuration (if strategy = direct)
account_mapping:
  # CSV accountId -> Google account email
  account_1: "test1@gmail.com"
  account_2: "test2@gmail.com"
  account_3: "test3@gmail.com"

# Monitoring settings
monitoring:
  enabled: true
  metrics_interval: 30  # seconds
  log_assignments: true
  log_releases: true

# Pool health checks
health_check:
  enabled: true
  interval: 60  # seconds
  min_available_accounts: 3
  auto_unblacklist_after_hours: 24  # Auto-recover blacklisted accounts
```

---

## Error Handling Strategy

### 6. Exception Hierarchy

```python
# src/core/account_assignment_manager.py

class AccountAssignmentError(Exception):
    """Base exception for account assignment errors"""
    pass


class PoolExhaustedError(AccountAssignmentError):
    """Raised when account pool is completely exhausted"""
    def __init__(self, metrics: PoolMetrics):
        self.metrics = metrics
        super().__init__(
            f"Account pool exhausted: {metrics.in_use}/{metrics.total_accounts} in use, "
            f"{metrics.blacklisted} blacklisted, {metrics.waiting_tasks} waiting"
        )


class StrategyError(AccountAssignmentError):
    """Raised when assignment strategy fails"""
    pass


class ReleaseError(AccountAssignmentError):
    """Raised when account release fails"""
    pass
```

### 7. Error Handling in DeviceAgent

```python
def run_once(self) -> bool:
    try:
        task = self.api.get_next(self.device_id)
        if not task:
            return False

        # Try to assign account
        try:
            account = self.account_assigner.assign_account(task, self.device_id)
        except PoolExhaustedError as e:
            # Log detailed metrics
            self.logger.error(
                f"Pool exhausted for task {task.id}: {e.metrics}"
            )
            # Return non-fatal error (will retry later)
            result = ExecResult(
                success=False,
                fatal=False,
                reason=ReasonCode.ACCOUNT_COOLDOWN,
                extra={"pool_metrics": e.metrics.__dict__}
            )
            self.api.post_finish(task.id, result)
            return False

        if account is None:
            # Policy is QUEUE or REJECT
            # Task will be retried later or dropped
            return False

        # Execute with account
        # ... (rest of execution logic)

    except Exception as e:
        self.logger.error(f"Unexpected error in device {self.device_id}: {e}")
        # Ensure account is released even on unexpected errors
        if 'account' in locals() and account is not None:
            self.account_assigner.release_account(
                task.id,
                ExecResult(success=False, fatal=True, reason=ReasonCode.UNKNOWN)
            )
        return False
```

---

## Monitoring and Metrics

### 8. Pool Monitoring Dashboard

**File:** `src/core/pool_monitor.py` (NEW)

```python
import threading
import time
from typing import Callable

from src.core.account_assignment_manager import AccountAssignmentManager, PoolMetrics
from src.ports import LoggerPort


class PoolMonitor:
    """Background thread to monitor account pool health"""

    def __init__(
        self,
        assigner: AccountAssignmentManager,
        logger: LoggerPort,
        interval: int = 30,  # seconds
        alert_callback: Callable[[PoolMetrics], None] = None
    ):
        self.assigner = assigner
        self.logger = logger
        self.interval = interval
        self.alert_callback = alert_callback

        self._thread = None
        self._stop_event = threading.Event()

    def start(self):
        """Start monitoring thread"""
        if self._thread is not None:
            self.logger.warn("Pool monitor already running")
            return

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        self.logger.info(f"Pool monitor started (interval: {self.interval}s)")

    def stop(self):
        """Stop monitoring thread"""
        if self._thread is None:
            return

        self._stop_event.set()
        self._thread.join(timeout=5)
        self._thread = None
        self.logger.info("Pool monitor stopped")

    def _monitor_loop(self):
        """Main monitoring loop"""
        while not self._stop_event.is_set():
            try:
                metrics = self.assigner.get_pool_status()
                self._log_metrics(metrics)

                # Check for alerts
                if metrics.available == 0:
                    self._alert_exhaustion(metrics)
                elif metrics.utilization_percent > 0.8:
                    self._alert_high_utilization(metrics)

                # Call custom callback
                if self.alert_callback:
                    self.alert_callback(metrics)

            except Exception as e:
                self.logger.error(f"Error in pool monitor: {e}")

            # Wait for next interval
            self._stop_event.wait(self.interval)

    def _log_metrics(self, metrics: PoolMetrics):
        """Log current pool metrics"""
        self.logger.info(
            f"📊 Pool Status: "
            f"{metrics.available}/{metrics.total_accounts} available "
            f"({metrics.utilization_percent*100:.1f}% utilization), "
            f"{metrics.in_use} in use, "
            f"{metrics.blacklisted} blacklisted, "
            f"{metrics.waiting_tasks} waiting"
        )

    def _alert_exhaustion(self, metrics: PoolMetrics):
        """Alert on pool exhaustion"""
        self.logger.error(
            f"🚨 CRITICAL: Account pool exhausted! "
            f"{metrics.waiting_tasks} tasks waiting"
        )

    def _alert_high_utilization(self, metrics: PoolMetrics):
        """Alert on high utilization"""
        self.logger.warn(
            f"⚠️ HIGH UTILIZATION: {metrics.utilization_percent*100:.1f}% "
            f"({metrics.available} accounts remaining)"
        )
```

### 9. Metrics Collection

**Add to Orchestrator:**

```python
class Orchestrator:
    def run(self):
        # ... initialization ...

        # Start pool monitoring
        pool_monitor = PoolMonitor(
            assigner=self.account_assigner,
            logger=self.logger,
            interval=30
        )
        pool_monitor.start()

        try:
            # ... run device agents ...
            pass
        finally:
            # Stop monitoring and collect final stats
            pool_monitor.stop()

            final_stats = self.account_assigner.get_assignment_stats()
            self.logger.info(f"📈 Final Assignment Stats: {final_stats}")

            # Save to report
            self._save_assignment_report(final_stats)

    def _save_assignment_report(self, stats: Dict):
        """Save assignment statistics to output"""
        report_path = self.config.output_dir / "account_assignment_report.json"

        with open(report_path, 'w') as f:
            json.dump(stats, f, indent=2)

        self.logger.info(f"Assignment report saved: {report_path}")
```

---

## Migration Plan

### 10. Backward Compatibility

To maintain backward compatibility during migration:

1. **CSV Format Unchanged:** Users continue using existing CSV files with `accountId` column
2. **Fallback Strategy:** If direct mapping fails, system falls back to round-robin
3. **Optional Account Pool:** If `google_accounts.json` is empty, system logs warning but continues
4. **Gradual Rollout:** Enable per-device or per-campaign basis

### 11. Migration Steps

**Phase 1: Preparation**
1. Create `AccountAssignmentManager` class
2. Add unit tests for assignment strategies
3. Create configuration schema

**Phase 2: Integration**
1. Modify `DeviceAgent` to use account assigner
2. Update executor interfaces
3. Update orchestrator initialization

**Phase 3: Testing**
1. Test with mock devices and small account pool
2. Verify thread safety with concurrent access
3. Test pool exhaustion scenarios

**Phase 4: Production Rollout**
1. Deploy with QUEUE exhaustion policy initially
2. Monitor metrics and adjust thresholds
3. Enable stricter policies (REJECT) after stabilization

---

## Testing Strategy

### 12. Unit Tests

**File:** `tests/test_account_assignment_manager.py` (NEW)

```python
import pytest
from src.core.account_assignment_manager import (
    AccountAssignmentManager,
    AssignmentStrategy,
    PoolExhaustionPolicy,
    PoolExhaustedError
)
from src.youtube.account_manager import AccountManager, GoogleAccount
from src.domain_models import Task, TaskMode, ExecResult, ReasonCode


@pytest.fixture
def mock_account_manager():
    """Create mock AccountManager with test accounts"""
    manager = AccountManager(accounts_file="tests/fixtures/test_accounts.json")
    # Add test accounts
    manager.accounts = [
        GoogleAccount(email="test1@gmail.com", password="pass1"),
        GoogleAccount(email="test2@gmail.com", password="pass2"),
        GoogleAccount(email="test3@gmail.com", password="pass3"),
    ]
    return manager


@pytest.fixture
def assigner(mock_account_manager, mock_logger):
    """Create AccountAssignmentManager for testing"""
    return AccountAssignmentManager(
        account_manager=mock_account_manager,
        logger=mock_logger,
        strategy=AssignmentStrategy.ROUND_ROBIN,
        exhaustion_policy=PoolExhaustionPolicy.QUEUE
    )


def test_assign_account_round_robin(assigner):
    """Test round-robin account assignment"""
    task1 = Task(id="t1", video_id="v1", account_id="a1", mode=TaskMode.COMMENT, payload={})
    task2 = Task(id="t2", video_id="v2", account_id="a2", mode=TaskMode.COMMENT, payload={})

    account1 = assigner.assign_account(task1, device_id="d1")
    account2 = assigner.assign_account(task2, device_id="d2")

    assert account1 is not None
    assert account2 is not None
    assert account1.email != account2.email  # Different accounts assigned


def test_release_account(assigner):
    """Test account release"""
    task = Task(id="t1", video_id="v1", account_id="a1", mode=TaskMode.COMMENT, payload={})

    account = assigner.assign_account(task, device_id="d1")
    assert account is not None

    result = ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN)
    released = assigner.release_account(task.id, result)

    assert released is True


def test_pool_exhaustion_queue_policy(assigner):
    """Test pool exhaustion with QUEUE policy"""
    # Assign all 3 accounts
    tasks = [
        Task(id=f"t{i}", video_id=f"v{i}", account_id=f"a{i}", mode=TaskMode.COMMENT, payload={})
        for i in range(3)
    ]

    for task in tasks:
        account = assigner.assign_account(task, device_id=f"d{task.id}")
        assert account is not None

    # 4th assignment should return None (queued)
    task4 = Task(id="t4", video_id="v4", account_id="a4", mode=TaskMode.COMMENT, payload={})
    account4 = assigner.assign_account(task4, device_id="d4")

    assert account4 is None  # Pool exhausted

    # Check metrics
    metrics = assigner.get_pool_status()
    assert metrics.available == 0
    assert metrics.in_use == 3


def test_blacklist_on_2fa(assigner, mock_account_manager):
    """Test account blacklisting on 2FA detection"""
    task = Task(id="t1", video_id="v1", account_id="a1", mode=TaskMode.COMMENT, payload={})

    account = assigner.assign_account(task, device_id="d1")
    assert account is not None

    # Simulate 2FA failure
    result = ExecResult(
        success=False,
        fatal=True,
        reason=ReasonCode.LOGIN_REQUIRED,
        extra={"error": "2FA required"}
    )

    assigner.release_account(task.id, result)

    # Verify account was blacklisted
    status = mock_account_manager.get_account_status(account.email)
    assert status["is_blacklisted"] is True


def test_direct_mapping_strategy(mock_account_manager, mock_logger):
    """Test direct mapping strategy"""
    assigner = AccountAssignmentManager(
        account_manager=mock_account_manager,
        logger=mock_logger,
        strategy=AssignmentStrategy.DIRECT_MAPPING
    )

    # CSV accountId matches email
    task = Task(
        id="t1",
        video_id="v1",
        account_id="test1@gmail.com",  # Direct email match
        mode=TaskMode.COMMENT,
        payload={}
    )

    account = assigner.assign_account(task, device_id="d1")
    assert account is not None
    assert account.email == "test1@gmail.com"


def test_concurrent_assignment(assigner):
    """Test thread-safe concurrent assignments"""
    import threading

    results = []

    def assign_task(task_id, device_id):
        task = Task(
            id=task_id,
            video_id="v1",
            account_id="a1",
            mode=TaskMode.COMMENT,
            payload={}
        )
        account = assigner.assign_account(task, device_id)
        results.append(account)

    # Spawn 10 threads trying to assign simultaneously
    threads = [
        threading.Thread(target=assign_task, args=(f"t{i}", f"d{i}"))
        for i in range(10)
    ]

    for t in threads:
        t.start()

    for t in threads:
        t.join()

    # Only 3 accounts available, so only 3 should succeed
    successful_assignments = [r for r in results if r is not None]
    assert len(successful_assignments) == 3
```

---

## Performance Considerations

### 13. Scalability Analysis

**Current System (16 devices):**
- Lock contention: Low (16 threads, ~1-2 assignments per second)
- Memory footprint: ~1KB per assignment record
- Expected throughput: 960 assignments/hour (1 per minute per device)

**Future Scale (100 devices):**
- Lock contention: Medium (100 threads)
- Consider lock-free data structures (e.g., `queue.Queue`)
- Monitor lock acquisition time

**Optimizations:**
1. **Lock-free queue:** Use `queue.Queue` for waiting tasks
2. **Read-write locks:** Use `threading.RLock` for read-heavy operations
3. **Assignment caching:** Cache assignment records in batches
4. **Metrics aggregation:** Aggregate metrics every 30s instead of real-time

---

## Configuration Examples

### 14. Production Configuration

```yaml
# config/account_assignment.prod.yml

strategy: round_robin
exhaustion_policy: queue

low_pool_threshold: 0.3  # Alert at 30% remaining (higher safety margin)
exhaustion_alert_enabled: true
wait_timeout: 120

monitoring:
  enabled: true
  metrics_interval: 30
  log_assignments: false  # Disable verbose logging in production
  log_releases: false

health_check:
  enabled: true
  interval: 60
  min_available_accounts: 5
  auto_unblacklist_after_hours: 24
```

### 15. Development Configuration

```yaml
# config/account_assignment.dev.yml

strategy: direct  # Test specific account mappings
exhaustion_policy: reject  # Fail fast in development

low_pool_threshold: 0.1
exhaustion_alert_enabled: true
wait_timeout: 30

account_mapping:
  test_account_1: "dev1@gmail.com"
  test_account_2: "dev2@gmail.com"

monitoring:
  enabled: true
  metrics_interval: 10  # More frequent monitoring
  log_assignments: true  # Verbose logging
  log_releases: true

health_check:
  enabled: true
  interval: 30
  min_available_accounts: 2
  auto_unblacklist_after_hours: 1  # Quick recovery in dev
```

---

## Summary

### Key Features

1. **Runtime Account Assignment:** Accounts assigned at execution time, not batch time
2. **Thread-Safe Rotation:** Lock-based concurrency control for 16 devices
3. **Multiple Strategies:** Direct mapping, round-robin, device affinity, least-used
4. **Pool Exhaustion Handling:** Queue, reject, wait, or alert policies
5. **Real-time Monitoring:** Background thread tracking pool health
6. **Blacklist Integration:** Automatic 2FA detection and account blacklisting
7. **Detailed Metrics:** Assignment history, usage counts, success rates

### Files to Create/Modify

**NEW FILES:**
- `src/core/account_assignment_manager.py` (500+ lines)
- `src/core/pool_monitor.py` (150+ lines)
- `config/account_assignment.yml`
- `tests/test_account_assignment_manager.py` (300+ lines)

**MODIFIED FILES:**
- `src/core/device_agent.py` (add account assignment logic)
- `src/core/orchestrator.py` (initialize account assigner)
- `src/ports.py` (add account parameter to executors)

**TOTAL EFFORT:** ~1000 lines of production code + 300 lines of tests

### Next Steps

1. Review and approve architecture design
2. Implement `AccountAssignmentManager` class
3. Write unit tests for assignment strategies
4. Integrate with `DeviceAgent` and `Orchestrator`
5. Test with mock devices
6. Deploy to production with monitoring

---

**Document End**
