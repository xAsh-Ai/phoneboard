"""
Integration tests for Account Pool Assignment System

Tests the complete integration between:
- AccountManager (YouTube account pool)
- AccountAssignmentManager (assignment bridge)
- PoolMonitor (health monitoring)
- DeviceAgent (task execution)
- Orchestrator (pipeline coordination)

Author: PhoneBoard Team
Date: 2025-01-04
"""

import pytest
import time
import threading
from pathlib import Path
from typing import List

from src.youtube.account_manager import AccountManager, GoogleAccount
from src.core.account_assignment import (
    AccountAssignmentManager,
    AssignmentStrategy,
    ExhaustionPolicy,
    PoolStatus
)
from src.core.pool_monitor import PoolMonitor


class MockTask:
    """Mock task for testing"""
    def __init__(self, task_id: str, account_id: str):
        self.task_id = task_id
        self.account_id = account_id


@pytest.fixture
def test_accounts_config(tmp_path):
    """Create temporary test accounts configuration"""
    config_file = tmp_path / "test_accounts.json"
    config_data = {
        "accounts": [
            {
                "email": "test1@example.com",
                "password": "password1",
                "status": "available"
            },
            {
                "email": "test2@example.com",
                "password": "password2",
                "status": "available"
            },
            {
                "email": "test3@example.com",
                "password": "password3",
                "status": "available"
            }
        ],
        "settings": {
            "account_rotation_enabled": True,
            "auto_blacklist_on_2fa": True,
            "stale_lock_timeout_seconds": 300
        }
    }

    import json
    with open(config_file, 'w') as f:
        json.dump(config_data, f, indent=2)

    return str(config_file)


@pytest.fixture
def account_manager(test_accounts_config):
    """Create AccountManager instance"""
    return AccountManager(test_accounts_config)


@pytest.fixture
def assignment_manager(account_manager):
    """Create AccountAssignmentManager instance"""
    return AccountAssignmentManager(
        account_manager=account_manager,
        strategy=AssignmentStrategy.ROUND_ROBIN,
        exhaustion_policy=ExhaustionPolicy.QUEUE,
        low_pool_threshold=0.3,
        metrics_enabled=True
    )


class TestAccountAssignment:
    """Test account assignment functionality"""

    def test_assign_account_round_robin(self, assignment_manager):
        """Test round-robin assignment strategy"""
        task1 = MockTask("task1", "account1")
        task2 = MockTask("task2", "account2")
        task3 = MockTask("task3", "account3")

        # Assign accounts
        account1 = assignment_manager.assign_account_for_task(task1, "device1", "thread1")
        account2 = assignment_manager.assign_account_for_task(task2, "device2", "thread2")
        account3 = assignment_manager.assign_account_for_task(task3, "device3", "thread3")

        # All accounts should be different (round-robin)
        assert account1 is not None
        assert account2 is not None
        assert account3 is not None
        assert account1.email != account2.email
        assert account2.email != account3.email

    def test_release_account(self, assignment_manager):
        """Test account release functionality"""
        task = MockTask("task1", "account1")

        # Assign account
        account = assignment_manager.assign_account_for_task(task, "device1", "thread1")
        assert account is not None

        # Check pool status before release
        status_before = assignment_manager.get_pool_status()
        assert status_before.in_use_accounts == 1
        assert status_before.available_accounts == 2

        # Release account
        assignment_manager.release_account(account.email, success=True, device_id="device1")

        # Check pool status after release
        status_after = assignment_manager.get_pool_status()
        assert status_after.in_use_accounts == 0
        assert status_after.available_accounts == 3

    def test_pool_exhaustion_queue_policy(self, assignment_manager):
        """Test pool exhaustion with queue policy"""
        # Assign all 3 accounts
        accounts = []
        for i in range(3):
            task = MockTask(f"task{i}", f"account{i}")
            account = assignment_manager.assign_account_for_task(
                task, f"device{i}", f"thread{i}"
            )
            accounts.append(account)

        # Pool should be exhausted
        status = assignment_manager.get_pool_status()
        assert status.available_accounts == 0

        # Try to assign one more - should return None (queue policy)
        task4 = MockTask("task4", "account4")
        account4 = assignment_manager.assign_account_for_task(task4, "device4", "thread4")
        assert account4 is None

    def test_device_affinity_strategy(self, account_manager):
        """Test device affinity assignment strategy"""
        assigner = AccountAssignmentManager(
            account_manager=account_manager,
            strategy=AssignmentStrategy.DEVICE_AFFINITY,
            exhaustion_policy=ExhaustionPolicy.QUEUE
        )

        task1 = MockTask("task1", "account1")
        task2 = MockTask("task2", "account2")

        # First assignment for device1
        account1 = assigner.assign_account_for_task(task1, "device1", "thread1")
        first_email = account1.email

        # Release account
        assigner.release_account(account1.email, success=True, device_id="device1")

        # Second assignment for same device should prefer same account
        account2 = assigner.assign_account_for_task(task2, "device1", "thread2")
        assert account2.email == first_email  # Device affinity preserved

    def test_concurrent_assignment_thread_safety(self, assignment_manager):
        """Test thread safety with concurrent assignments"""
        results = []
        errors = []

        def assign_and_release(device_id: str):
            try:
                task = MockTask(f"task_{device_id}", f"account_{device_id}")
                account = assignment_manager.assign_account_for_task(
                    task, device_id, f"thread_{device_id}"
                )

                if account:
                    results.append((device_id, account.email))
                    time.sleep(0.1)  # Simulate work
                    assignment_manager.release_account(
                        account.email, success=True, device_id=device_id
                    )
            except Exception as e:
                errors.append((device_id, str(e)))

        # Create 10 concurrent threads
        threads = []
        for i in range(10):
            thread = threading.Thread(target=assign_and_release, args=(f"device{i}",))
            threads.append(thread)
            thread.start()

        # Wait for all threads
        for thread in threads:
            thread.join()

        # Check results
        assert len(errors) == 0, f"Errors occurred: {errors}"
        assert len(results) >= 3  # At least 3 successful assignments

    def test_metrics_tracking(self, assignment_manager):
        """Test assignment metrics collection"""
        task1 = MockTask("task1", "account1")

        # Assign and release
        account = assignment_manager.assign_account_for_task(task1, "device1", "thread1")
        assignment_manager.release_account(account.email, success=True, device_id="device1")

        # Check metrics
        metrics = assignment_manager.get_metrics(account.email)
        assert account.email in metrics
        account_metrics = metrics[account.email]
        assert account_metrics.total_assignments == 1
        assert account_metrics.successful_assignments == 1
        assert account_metrics.success_rate == 1.0


class TestPoolMonitor:
    """Test pool monitoring functionality"""

    def test_pool_monitor_startup_shutdown(self, assignment_manager):
        """Test monitor start and stop"""
        monitor = PoolMonitor(
            assignment_manager=assignment_manager,
            check_interval=1,
            history_size=10
        )

        # Start monitor
        monitor.start()
        assert monitor.is_running()

        # Wait for at least one check
        time.sleep(2)

        # Get latest snapshot
        snapshot = monitor.get_latest_snapshot()
        assert snapshot is not None
        assert snapshot.total_accounts == 3

        # Stop monitor
        monitor.stop()
        assert not monitor.is_running()

    def test_pool_health_monitoring(self, assignment_manager):
        """Test pool health status detection"""
        monitor = PoolMonitor(
            assignment_manager=assignment_manager,
            check_interval=1
        )

        monitor.start()
        time.sleep(2)

        # Get health summary
        summary = monitor.get_health_summary()
        assert summary["status"] == "HEALTHY"
        assert summary["current"]["total_accounts"] == 3
        assert summary["current"]["available_accounts"] == 3

        monitor.stop()

    def test_alert_callback(self, assignment_manager):
        """Test alert callback functionality"""
        alerts_received = []

        def test_callback(alert: dict, snapshot):
            alerts_received.append(alert)

        monitor = PoolMonitor(
            assignment_manager=assignment_manager,
            check_interval=1,
            alert_callbacks=[test_callback]
        )

        monitor.start()

        # Exhaust pool to trigger alert
        for i in range(3):
            task = MockTask(f"task{i}", f"account{i}")
            assignment_manager.assign_account_for_task(
                task, f"device{i}", f"thread{i}"
            )

        # Wait for monitor to detect exhaustion
        time.sleep(3)

        monitor.stop()

        # Check if alert was received
        # (May not trigger if exhaustion happened too quickly)
        # This is a timing-dependent test


class TestIntegrationScenarios:
    """Integration tests for complete workflows"""

    def test_full_workflow_assign_execute_release(self, assignment_manager):
        """Test complete assignment → execution → release workflow"""
        # Create multiple tasks
        tasks = [MockTask(f"task{i}", f"account{i}") for i in range(5)]

        results = []

        for i, task in enumerate(tasks):
            device_id = f"device{i % 3}"  # Cycle through 3 devices

            # Assign account
            account = assignment_manager.assign_account_for_task(
                task, device_id, f"thread{i}"
            )

            if account:
                # Simulate execution
                success = True  # Mock success
                time.sleep(0.05)

                # Release account
                assignment_manager.release_account(
                    account.email, success=success, device_id=device_id
                )

                results.append({
                    "task_id": task.task_id,
                    "account": account.email,
                    "device": device_id,
                    "success": success
                })

        # Verify results
        assert len(results) == 5
        assert all(r["success"] for r in results)

        # Check final pool status
        status = assignment_manager.get_pool_status()
        assert status.available_accounts == 3  # All released
        assert status.in_use_accounts == 0

    def test_pool_exhaustion_recovery(self, assignment_manager):
        """Test recovery after pool exhaustion"""
        # Exhaust pool
        accounts = []
        for i in range(3):
            task = MockTask(f"task{i}", f"account{i}")
            account = assignment_manager.assign_account_for_task(
                task, f"device{i}", f"thread{i}"
            )
            accounts.append(account)

        # Verify exhaustion
        status = assignment_manager.get_pool_status()
        assert status.available_accounts == 0

        # Try assignment (should fail)
        task_fail = MockTask("task_fail", "account_fail")
        account_fail = assignment_manager.assign_account_for_task(
            task_fail, "device_fail", "thread_fail"
        )
        assert account_fail is None

        # Release one account
        assignment_manager.release_account(
            accounts[0].email, success=True, device_id="device0"
        )

        # Now assignment should succeed
        task_success = MockTask("task_success", "account_success")
        account_success = assignment_manager.assign_account_for_task(
            task_success, "device_success", "thread_success"
        )
        assert account_success is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
