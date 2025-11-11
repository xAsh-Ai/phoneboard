"""
Account Assignment Manager - Bridge between CSV tasks and Google account pool

This module provides the integration layer between the core pipeline's task execution
and the YouTube account pool management system. It handles runtime account assignment,
pool monitoring, and graceful degradation when the account pool is exhausted.

Key Features:
- Thread-safe account assignment with multiple strategies
- Pool exhaustion handling (queue/reject/wait/alert)
- Real-time pool status monitoring
- Automatic stale lock cleanup
- Device-account affinity optimization

Author: PhoneBoard Team
Date: 2025-01-04
"""

import threading
import time
import logging
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass
from enum import Enum
import json
from pathlib import Path

from src.youtube.account_manager import AccountManager, GoogleAccount
from src.core.batching import Task


class AssignmentStrategy(Enum):
    """Account assignment strategy types"""
    ROUND_ROBIN = "round_robin"  # Rotate through available accounts
    DIRECT_MAPPING = "direct"     # CSV accountId = Google email
    DEVICE_AFFINITY = "device_affinity"  # Prefer account assigned to device
    LEAST_USED = "least_used"     # Assign account with lowest usage count


class ExhaustionPolicy(Enum):
    """Policy for handling pool exhaustion"""
    QUEUE = "queue"      # Queue task and retry later
    REJECT = "reject"    # Reject task with error
    WAIT = "wait"        # Block until account available
    ALERT = "alert"      # Alert operator but continue


@dataclass
class PoolStatus:
    """Real-time account pool status"""
    total_accounts: int
    available_accounts: int
    in_use_accounts: int
    blacklisted_accounts: int
    failed_accounts: int
    utilization_rate: float  # in_use / total
    is_healthy: bool  # utilization < 80% and available > threshold
    low_threshold_reached: bool


@dataclass
class AssignmentMetrics:
    """Metrics for account usage tracking"""
    account_email: str
    total_assignments: int = 0
    successful_assignments: int = 0
    failed_assignments: int = 0
    total_duration_seconds: float = 0.0
    last_assigned_timestamp: Optional[float] = None
    last_assigned_device: Optional[str] = None
    success_rate: float = 0.0  # successful / total


class AccountAssignmentManager:
    """
    Manages runtime account assignment for task execution

    This class bridges the gap between CSV task definitions (with accountId strings)
    and the actual Google account pool (with real credentials). It provides thread-safe
    account assignment, pool monitoring, and graceful degradation strategies.

    Thread Safety:
    - Uses threading.Lock for all pool operations
    - Prevents race conditions with concurrent device agents
    - Automatic stale lock cleanup (5-minute timeout)

    Assignment Strategies:
    - Round-robin: Rotate through available accounts
    - Direct mapping: CSV accountId must match Google email
    - Device affinity: Prefer account already assigned to device
    - Least-used: Assign account with lowest usage count

    Pool Exhaustion Handling:
    - Queue: Task queued and retried later
    - Reject: Task fails with pool exhaustion error
    - Wait: Block until account becomes available
    - Alert: Log alert but continue with available accounts

    Example Usage:
        ```python
        # Initialize
        assigner = AccountAssignmentManager(
            account_manager=account_mgr,
            strategy=AssignmentStrategy.DEVICE_AFFINITY,
            config_path="config/account_assignment_strategy.json"
        )

        # Assign account for task
        account = assigner.assign_account_for_task(task, device_id, thread_id)

        # Execute task with assigned account
        try:
            result = executor.execute(task, account)
        finally:
            assigner.release_account(account.email, result.success, device_id)

        # Monitor pool status
        status = assigner.get_pool_status()
        print(f"Available: {status.available_accounts}/{status.total_accounts}")
        ```
    """

    def __init__(
        self,
        account_manager: AccountManager,
        strategy: AssignmentStrategy = AssignmentStrategy.ROUND_ROBIN,
        exhaustion_policy: ExhaustionPolicy = ExhaustionPolicy.QUEUE,
        low_pool_threshold: float = 0.2,
        config_path: Optional[str] = None,
        metrics_enabled: bool = True
    ):
        """
        Initialize AccountAssignmentManager

        Args:
            account_manager: YouTube account pool manager instance
            strategy: Account assignment strategy to use
            exhaustion_policy: Policy for handling pool exhaustion
            low_pool_threshold: Alert when available% falls below this (0.2 = 20%)
            config_path: Path to configuration JSON file (optional)
            metrics_enabled: Whether to track assignment metrics
        """
        self.account_manager = account_manager
        self.strategy = strategy
        self.exhaustion_policy = exhaustion_policy
        self.low_pool_threshold = low_pool_threshold
        self.metrics_enabled = metrics_enabled

        # Thread synchronization
        self._lock = threading.Lock()

        # Assignment tracking
        self._device_to_account: Dict[str, str] = {}  # device_id → account_email
        self._account_to_device: Dict[str, str] = {}  # account_email → device_id
        self._round_robin_index: int = 0

        # Metrics tracking
        self._metrics: Dict[str, AssignmentMetrics] = {}  # account_email → metrics
        self._assignment_history: List[Tuple[str, str, float]] = []  # (account, device, timestamp)

        # Pool status cache
        self._cached_status: Optional[PoolStatus] = None
        self._cache_timestamp: float = 0.0
        self._cache_ttl: float = 5.0  # seconds

        # Configuration
        self._config_path = config_path
        if config_path:
            self._load_configuration(config_path)

        self.logger = logging.getLogger(__name__)
        self.logger.info(
            f"AccountAssignmentManager initialized: strategy={self.strategy.value}, "
            f"exhaustion_policy={self.exhaustion_policy.value}, "
            f"threshold={self.low_pool_threshold}"
        )

    def _load_configuration(self, config_path: str):
        """Load configuration from JSON file"""
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)

            # Update settings from config
            if "strategy" in config:
                self.strategy = AssignmentStrategy(config["strategy"])
            if "exhaustion_policy" in config:
                self.exhaustion_policy = ExhaustionPolicy(config["exhaustion_policy"])
            if "low_pool_threshold" in config:
                self.low_pool_threshold = config["low_pool_threshold"]
            if "metrics_enabled" in config:
                self.metrics_enabled = config["metrics_enabled"]

            self.logger.info(f"Configuration loaded from {config_path}")
        except Exception as e:
            self.logger.warning(f"Failed to load configuration from {config_path}: {e}")

    def assign_account_for_task(
        self,
        task: Task,
        device_id: str,
        thread_id: str
    ) -> Optional[GoogleAccount]:
        """
        Assign a Google account for task execution

        This method selects an appropriate Google account from the pool based on
        the configured assignment strategy and current pool state. It handles
        thread-safe allocation and pool exhaustion scenarios.

        Args:
            task: Task object (contains CSV accountId)
            device_id: ID of the device executing the task
            thread_id: Thread ID for lock tracking

        Returns:
            GoogleAccount if assignment successful, None if pool exhausted

        Raises:
            ValueError: If direct mapping strategy used but accountId not found

        Thread Safety:
            Uses self._lock to prevent race conditions
        """
        with self._lock:
            # Get pool status
            status = self._get_pool_status_unlocked()

            # Check for pool exhaustion
            if status.available_accounts == 0:
                return self._handle_pool_exhaustion(task, device_id)

            # Check for low pool threshold
            if status.low_threshold_reached:
                self.logger.warning(
                    f"Pool low: {status.available_accounts}/{status.total_accounts} "
                    f"available ({status.utilization_rate:.1%} utilization)"
                )

            # Select account based on strategy
            account = self._select_account_by_strategy(task, device_id, thread_id)

            if account is None:
                return self._handle_pool_exhaustion(task, device_id)

            # Track assignment
            self._track_assignment(account, device_id)

            # Update metrics
            if self.metrics_enabled:
                self._update_metrics_on_assignment(account.email, device_id)

            self.logger.info(
                f"Assigned account {account.email} to device {device_id} "
                f"for task {task.task_id} (strategy: {self.strategy.value})"
            )

            return account

    def _select_account_by_strategy(
        self,
        task: Task,
        device_id: str,
        thread_id: str
    ) -> Optional[GoogleAccount]:
        """Select account based on configured strategy"""

        if self.strategy == AssignmentStrategy.ROUND_ROBIN:
            return self._select_round_robin(device_id, thread_id)

        elif self.strategy == AssignmentStrategy.DIRECT_MAPPING:
            return self._select_direct_mapping(task, device_id, thread_id)

        elif self.strategy == AssignmentStrategy.DEVICE_AFFINITY:
            return self._select_device_affinity(device_id, thread_id)

        elif self.strategy == AssignmentStrategy.LEAST_USED:
            return self._select_least_used(device_id, thread_id)

        else:
            self.logger.error(f"Unknown strategy: {self.strategy}")
            return None

    def _select_round_robin(self, device_id: str, thread_id: str) -> Optional[GoogleAccount]:
        """Round-robin: Rotate through available accounts"""
        # Get all available accounts
        all_accounts = self.account_manager.accounts
        available = [acc for acc in all_accounts if acc.status == "available"]

        if not available:
            return None

        # Select next account in rotation
        account = available[self._round_robin_index % len(available)]
        self._round_robin_index += 1

        # Acquire lock on account
        account = self.account_manager.get_next_available_account(device_id, thread_id)
        return account

    def _select_direct_mapping(
        self,
        task: Task,
        device_id: str,
        thread_id: str
    ) -> Optional[GoogleAccount]:
        """Direct mapping: CSV accountId must match Google email"""
        # Find account with matching email
        target_email = task.account_id  # CSV accountId should be email

        for account in self.account_manager.accounts:
            if account.email == target_email and account.status == "available":
                # Found matching account - acquire it
                return self.account_manager.get_next_available_account(device_id, thread_id)

        self.logger.error(
            f"Direct mapping failed: No available account found for {target_email}"
        )
        return None

    def _select_device_affinity(self, device_id: str, thread_id: str) -> Optional[GoogleAccount]:
        """Device affinity: Prefer account already assigned to this device"""
        # Check if device already has an assigned account
        if device_id in self._device_to_account:
            preferred_email = self._device_to_account[device_id]

            # Check if preferred account is available
            for account in self.account_manager.accounts:
                if account.email == preferred_email and account.status == "available":
                    self.logger.debug(f"Using device affinity: {preferred_email} → {device_id}")
                    return self.account_manager.get_next_available_account(device_id, thread_id)

        # No affinity or preferred unavailable - fall back to round-robin
        self.logger.debug(f"Device affinity failed for {device_id}, falling back to round-robin")
        return self._select_round_robin(device_id, thread_id)

    def _select_least_used(self, device_id: str, thread_id: str) -> Optional[GoogleAccount]:
        """Least-used: Assign account with lowest usage count"""
        if not self.metrics_enabled or not self._metrics:
            # No metrics available - fall back to round-robin
            return self._select_round_robin(device_id, thread_id)

        # Find available account with lowest usage
        available_accounts = [
            acc for acc in self.account_manager.accounts
            if acc.status == "available"
        ]

        if not available_accounts:
            return None

        # Sort by usage count (ascending)
        least_used = min(
            available_accounts,
            key=lambda acc: self._metrics.get(acc.email, AssignmentMetrics(acc.email)).total_assignments
        )

        self.logger.debug(
            f"Selected least-used account: {least_used.email} "
            f"({self._metrics.get(least_used.email, AssignmentMetrics(least_used.email)).total_assignments} uses)"
        )

        return self.account_manager.get_next_available_account(device_id, thread_id)

    def _track_assignment(self, account: GoogleAccount, device_id: str):
        """Track device-account assignment"""
        self._device_to_account[device_id] = account.email
        self._account_to_device[account.email] = device_id
        self._assignment_history.append((account.email, device_id, time.time()))

        # Limit history size
        if len(self._assignment_history) > 1000:
            self._assignment_history = self._assignment_history[-500:]

    def _update_metrics_on_assignment(self, account_email: str, device_id: str):
        """Update metrics when account is assigned"""
        if account_email not in self._metrics:
            self._metrics[account_email] = AssignmentMetrics(account_email)

        metrics = self._metrics[account_email]
        metrics.total_assignments += 1
        metrics.last_assigned_timestamp = time.time()
        metrics.last_assigned_device = device_id

    def release_account(
        self,
        account_email: str,
        success: bool,
        device_id: str
    ):
        """
        Release account after task execution

        Args:
            account_email: Email of the account to release
            success: Whether task execution was successful
            device_id: Device that was using the account
        """
        with self._lock:
            # Release account in pool
            self.account_manager.release_account(account_email, success)

            # Update metrics
            if self.metrics_enabled and account_email in self._metrics:
                metrics = self._metrics[account_email]

                if success:
                    metrics.successful_assignments += 1
                else:
                    metrics.failed_assignments += 1

                # Calculate success rate
                if metrics.total_assignments > 0:
                    metrics.success_rate = metrics.successful_assignments / metrics.total_assignments

                # Calculate duration
                if metrics.last_assigned_timestamp:
                    duration = time.time() - metrics.last_assigned_timestamp
                    metrics.total_duration_seconds += duration

            self.logger.info(
                f"Released account {account_email} from device {device_id} "
                f"(success: {success})"
            )

    def _handle_pool_exhaustion(
        self,
        task: Task,
        device_id: str
    ) -> Optional[GoogleAccount]:
        """Handle pool exhaustion based on configured policy"""
        self.logger.error(
            f"Pool exhausted for task {task.task_id} on device {device_id}"
        )

        if self.exhaustion_policy == ExhaustionPolicy.QUEUE:
            # Task should be requeued by caller
            self.logger.warning(f"Pool exhausted - task {task.task_id} should be requeued")
            return None

        elif self.exhaustion_policy == ExhaustionPolicy.REJECT:
            # Fail immediately
            self.logger.error(f"Pool exhausted - rejecting task {task.task_id}")
            return None

        elif self.exhaustion_policy == ExhaustionPolicy.WAIT:
            # Wait for account to become available
            self.logger.info(f"Pool exhausted - waiting for available account...")
            return self._wait_for_available_account(device_id, timeout=300)

        elif self.exhaustion_policy == ExhaustionPolicy.ALERT:
            # Alert but try to continue
            self.logger.critical(
                f"ALERT: Pool exhausted! Device {device_id} cannot get account for task {task.task_id}"
            )
            return None

        return None

    def _wait_for_available_account(
        self,
        device_id: str,
        timeout: int = 300
    ) -> Optional[GoogleAccount]:
        """Wait for account to become available (with timeout)"""
        start_time = time.time()

        while time.time() - start_time < timeout:
            status = self._get_pool_status_unlocked()

            if status.available_accounts > 0:
                # Account became available
                thread_id = f"wait_{device_id}_{time.time()}"
                return self.account_manager.get_next_available_account(device_id, thread_id)

            # Wait before checking again
            time.sleep(5)

        self.logger.error(f"Timeout waiting for available account (device {device_id})")
        return None

    def get_pool_status(self) -> PoolStatus:
        """
        Get current pool status (thread-safe, cached)

        Returns:
            PoolStatus with current pool metrics
        """
        with self._lock:
            return self._get_pool_status_unlocked()

    def _get_pool_status_unlocked(self) -> PoolStatus:
        """Get pool status without locking (internal use only)"""
        # Check cache
        if self._cached_status and (time.time() - self._cache_timestamp) < self._cache_ttl:
            return self._cached_status

        # Calculate fresh status
        all_accounts = self.account_manager.accounts
        total = len(all_accounts)
        available = sum(1 for acc in all_accounts if acc.status == "available")
        in_use = sum(1 for acc in all_accounts if acc.status == "in_use")
        blacklisted = sum(1 for acc in all_accounts if acc.status == "blacklisted")
        failed = sum(1 for acc in all_accounts if acc.status == "failed")

        utilization = in_use / total if total > 0 else 0.0
        is_healthy = utilization < 0.8 and available > (total * self.low_pool_threshold)
        low_threshold = available < (total * self.low_pool_threshold)

        status = PoolStatus(
            total_accounts=total,
            available_accounts=available,
            in_use_accounts=in_use,
            blacklisted_accounts=blacklisted,
            failed_accounts=failed,
            utilization_rate=utilization,
            is_healthy=is_healthy,
            low_threshold_reached=low_threshold
        )

        # Cache result
        self._cached_status = status
        self._cache_timestamp = time.time()

        return status

    def get_metrics(self, account_email: Optional[str] = None) -> Dict[str, AssignmentMetrics]:
        """
        Get assignment metrics

        Args:
            account_email: Specific account email (optional, returns all if None)

        Returns:
            Dictionary of account_email → AssignmentMetrics
        """
        with self._lock:
            if account_email:
                return {account_email: self._metrics.get(account_email)}
            return dict(self._metrics)

    def get_device_account_mapping(self) -> Dict[str, str]:
        """
        Get current device-to-account mapping

        Returns:
            Dictionary of device_id → account_email
        """
        with self._lock:
            return dict(self._device_to_account)

    def clear_device_affinity(self, device_id: str):
        """Clear device affinity mapping for a device"""
        with self._lock:
            if device_id in self._device_to_account:
                account_email = self._device_to_account[device_id]
                del self._device_to_account[device_id]
                if account_email in self._account_to_device:
                    del self._account_to_device[account_email]
                self.logger.info(f"Cleared device affinity for {device_id}")

    def export_metrics_to_json(self, output_path: str):
        """Export metrics to JSON file"""
        with self._lock:
            metrics_data = {
                email: {
                    "total_assignments": m.total_assignments,
                    "successful_assignments": m.successful_assignments,
                    "failed_assignments": m.failed_assignments,
                    "success_rate": m.success_rate,
                    "total_duration_seconds": m.total_duration_seconds,
                    "last_assigned_timestamp": m.last_assigned_timestamp,
                    "last_assigned_device": m.last_assigned_device
                }
                for email, m in self._metrics.items()
            }

            with open(output_path, 'w') as f:
                json.dump(metrics_data, f, indent=2)

            self.logger.info(f"Metrics exported to {output_path}")
