"""
Pool Monitor - Real-time monitoring and alerting for account pool health

This module provides background monitoring of the account pool status with
configurable alerting thresholds. It runs in a separate thread and periodically
checks pool health, logging warnings and critical alerts as needed.

Key Features:
- Background thread monitoring with configurable interval
- Threshold-based alerting (low pool, high utilization, blacklist rate)
- Graceful shutdown with threading.Event
- Metrics collection and history tracking
- Integration with AccountAssignmentManager

Author: PhoneBoard Team
Date: 2025-01-04
"""

import threading
import time
import logging
from typing import Optional, List, Callable
from dataclasses import dataclass
from datetime import datetime


@dataclass
class PoolHealthSnapshot:
    """Snapshot of pool health at a specific time"""
    timestamp: float
    total_accounts: int
    available_accounts: int
    in_use_accounts: int
    blacklisted_accounts: int
    failed_accounts: int
    utilization_rate: float
    is_healthy: bool
    low_threshold_reached: bool


class PoolMonitor:
    """
    Background monitor for account pool health

    This class runs in a separate thread and periodically checks the account pool
    status, logging alerts when thresholds are exceeded. It provides real-time
    visibility into pool health and can trigger custom callbacks for critical events.

    Thread Safety:
    - Runs in dedicated background thread
    - Uses threading.Event for graceful shutdown
    - Thread-safe callbacks execution

    Alert Thresholds:
    - Low pool: Available accounts < threshold%
    - High utilization: In-use accounts > 80%
    - High blacklist rate: Blacklisted > 30%
    - Critical exhaustion: Available = 0

    Example Usage:
        ```python
        # Initialize monitor
        monitor = PoolMonitor(
            assignment_manager=assigner,
            check_interval=30,
            alert_callbacks=[send_slack_alert, log_to_file]
        )

        # Start monitoring
        monitor.start()

        # Check status
        latest = monitor.get_latest_snapshot()
        print(f"Pool health: {latest.is_healthy}")

        # Stop monitoring
        monitor.stop()
        ```
    """

    def __init__(
        self,
        assignment_manager,  # AccountAssignmentManager
        check_interval: int = 30,
        alert_callbacks: Optional[List[Callable]] = None,
        history_size: int = 100
    ):
        """
        Initialize PoolMonitor

        Args:
            assignment_manager: AccountAssignmentManager instance to monitor
            check_interval: Seconds between health checks (default: 30)
            alert_callbacks: List of callback functions for alerts (optional)
            history_size: Number of snapshots to keep in history (default: 100)
        """
        self.assignment_manager = assignment_manager
        self.check_interval = check_interval
        self.alert_callbacks = alert_callbacks or []
        self.history_size = history_size

        # Thread control
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._is_running = False

        # History tracking
        self._history: List[PoolHealthSnapshot] = []
        self._lock = threading.Lock()

        # Alert tracking (prevent alert spam)
        self._last_alert_time: float = 0.0
        self._alert_cooldown: float = 300.0  # 5 minutes between duplicate alerts

        self.logger = logging.getLogger(__name__)

    def start(self):
        """Start the monitoring thread"""
        if self._is_running:
            self.logger.warning("PoolMonitor already running")
            return

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        self._is_running = True

        self.logger.info(f"PoolMonitor started (check_interval={self.check_interval}s)")

    def stop(self, timeout: int = 10):
        """
        Stop the monitoring thread gracefully

        Args:
            timeout: Maximum seconds to wait for thread shutdown
        """
        if not self._is_running:
            self.logger.warning("PoolMonitor not running")
            return

        self._stop_event.set()

        if self._thread:
            self._thread.join(timeout=timeout)

        self._is_running = False
        self.logger.info("PoolMonitor stopped")

    def _monitor_loop(self):
        """Main monitoring loop (runs in background thread)"""
        self.logger.info("PoolMonitor loop started")

        while not self._stop_event.is_set():
            try:
                # Get current pool status
                status = self.assignment_manager.get_pool_status()

                # Create snapshot
                snapshot = PoolHealthSnapshot(
                    timestamp=time.time(),
                    total_accounts=status.total_accounts,
                    available_accounts=status.available_accounts,
                    in_use_accounts=status.in_use_accounts,
                    blacklisted_accounts=status.blacklisted_accounts,
                    failed_accounts=status.failed_accounts,
                    utilization_rate=status.utilization_rate,
                    is_healthy=status.is_healthy,
                    low_threshold_reached=status.low_threshold_reached
                )

                # Store in history
                with self._lock:
                    self._history.append(snapshot)
                    if len(self._history) > self.history_size:
                        self._history = self._history[-self.history_size:]

                # Check for alerts
                self._check_alerts(snapshot)

                # Log status (debug level)
                self.logger.debug(
                    f"Pool status: {snapshot.available_accounts}/{snapshot.total_accounts} available, "
                    f"utilization: {snapshot.utilization_rate:.1%}, "
                    f"healthy: {snapshot.is_healthy}"
                )

            except Exception as e:
                self.logger.error(f"Error in monitor loop: {e}", exc_info=True)

            # Wait before next check (or until stop event)
            self._stop_event.wait(self.check_interval)

        self.logger.info("PoolMonitor loop ended")

    def _check_alerts(self, snapshot: PoolHealthSnapshot):
        """Check snapshot for alert conditions"""
        alerts = []

        # Critical: Pool exhausted
        if snapshot.available_accounts == 0:
            alerts.append({
                "level": "CRITICAL",
                "message": f"Pool exhausted! 0/{snapshot.total_accounts} accounts available",
                "type": "pool_exhaustion"
            })

        # Warning: Low pool threshold
        elif snapshot.low_threshold_reached:
            alerts.append({
                "level": "WARNING",
                "message": (
                    f"Pool low: {snapshot.available_accounts}/{snapshot.total_accounts} available "
                    f"({snapshot.utilization_rate:.1%} utilization)"
                ),
                "type": "low_pool"
            })

        # Warning: High utilization
        if snapshot.utilization_rate > 0.8:
            alerts.append({
                "level": "WARNING",
                "message": (
                    f"High utilization: {snapshot.utilization_rate:.1%} "
                    f"({snapshot.in_use_accounts}/{snapshot.total_accounts} in use)"
                ),
                "type": "high_utilization"
            })

        # Warning: High blacklist rate
        blacklist_rate = snapshot.blacklisted_accounts / snapshot.total_accounts if snapshot.total_accounts > 0 else 0
        if blacklist_rate > 0.3:
            alerts.append({
                "level": "WARNING",
                "message": (
                    f"High blacklist rate: {blacklist_rate:.1%} "
                    f"({snapshot.blacklisted_accounts}/{snapshot.total_accounts} blacklisted)"
                ),
                "type": "high_blacklist"
            })

        # Process alerts
        for alert in alerts:
            self._process_alert(alert, snapshot)

    def _process_alert(self, alert: dict, snapshot: PoolHealthSnapshot):
        """Process and dispatch an alert"""
        # Check cooldown (prevent spam)
        current_time = time.time()
        if current_time - self._last_alert_time < self._alert_cooldown:
            return  # Skip alert during cooldown

        # Log alert
        if alert["level"] == "CRITICAL":
            self.logger.critical(alert["message"])
        elif alert["level"] == "WARNING":
            self.logger.warning(alert["message"])

        # Execute callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert, snapshot)
            except Exception as e:
                self.logger.error(f"Error in alert callback: {e}", exc_info=True)

        # Update cooldown timer
        self._last_alert_time = current_time

    def get_latest_snapshot(self) -> Optional[PoolHealthSnapshot]:
        """Get the most recent pool health snapshot"""
        with self._lock:
            return self._history[-1] if self._history else None

    def get_history(self, count: Optional[int] = None) -> List[PoolHealthSnapshot]:
        """
        Get pool health history

        Args:
            count: Number of recent snapshots to return (None = all)

        Returns:
            List of PoolHealthSnapshot in chronological order
        """
        with self._lock:
            if count is None:
                return list(self._history)
            return list(self._history[-count:])

    def get_average_utilization(self, minutes: int = 60) -> float:
        """
        Get average pool utilization over specified time window

        Args:
            minutes: Time window in minutes

        Returns:
            Average utilization rate (0.0 to 1.0)
        """
        cutoff_time = time.time() - (minutes * 60)

        with self._lock:
            recent_snapshots = [
                s for s in self._history
                if s.timestamp >= cutoff_time
            ]

        if not recent_snapshots:
            return 0.0

        total_utilization = sum(s.utilization_rate for s in recent_snapshots)
        return total_utilization / len(recent_snapshots)

    def get_health_summary(self) -> dict:
        """
        Get comprehensive pool health summary

        Returns:
            Dictionary with current status, trends, and alerts
        """
        latest = self.get_latest_snapshot()

        if not latest:
            return {
                "status": "NO_DATA",
                "message": "No monitoring data available"
            }

        # Calculate trends
        avg_utilization_1h = self.get_average_utilization(minutes=60)
        avg_utilization_15m = self.get_average_utilization(minutes=15)

        utilization_trend = "STABLE"
        if avg_utilization_15m > avg_utilization_1h + 0.15:
            utilization_trend = "INCREASING"
        elif avg_utilization_15m < avg_utilization_1h - 0.15:
            utilization_trend = "DECREASING"

        # Build summary
        return {
            "status": "HEALTHY" if latest.is_healthy else "UNHEALTHY",
            "timestamp": datetime.fromtimestamp(latest.timestamp).isoformat(),
            "current": {
                "total_accounts": latest.total_accounts,
                "available_accounts": latest.available_accounts,
                "in_use_accounts": latest.in_use_accounts,
                "blacklisted_accounts": latest.blacklisted_accounts,
                "failed_accounts": latest.failed_accounts,
                "utilization_rate": f"{latest.utilization_rate:.1%}"
            },
            "trends": {
                "utilization_1h": f"{avg_utilization_1h:.1%}",
                "utilization_15m": f"{avg_utilization_15m:.1%}",
                "trend": utilization_trend
            },
            "alerts": {
                "low_pool": latest.low_threshold_reached,
                "pool_exhausted": latest.available_accounts == 0,
                "high_utilization": latest.utilization_rate > 0.8,
                "high_blacklist": (latest.blacklisted_accounts / latest.total_accounts) > 0.3 if latest.total_accounts > 0 else False
            }
        }

    def is_running(self) -> bool:
        """Check if monitor is currently running"""
        return self._is_running

    def add_alert_callback(self, callback: Callable):
        """Add a new alert callback function"""
        self.alert_callbacks.append(callback)
        self.logger.info(f"Added alert callback: {callback.__name__}")

    def remove_alert_callback(self, callback: Callable):
        """Remove an alert callback function"""
        if callback in self.alert_callbacks:
            self.alert_callbacks.remove(callback)
            self.logger.info(f"Removed alert callback: {callback.__name__}")


# Example alert callback functions

def slack_alert_callback(alert: dict, snapshot: PoolHealthSnapshot):
    """Example callback: Send alert to Slack (placeholder)"""
    # TODO: Implement Slack webhook integration
    print(f"[SLACK] {alert['level']}: {alert['message']}")


def email_alert_callback(alert: dict, snapshot: PoolHealthSnapshot):
    """Example callback: Send email alert (placeholder)"""
    # TODO: Implement email notification
    print(f"[EMAIL] {alert['level']}: {alert['message']}")


def file_alert_callback(alert: dict, snapshot: PoolHealthSnapshot):
    """Example callback: Write alert to file"""
    timestamp = datetime.fromtimestamp(snapshot.timestamp).isoformat()
    log_line = f"{timestamp} | {alert['level']} | {alert['type']} | {alert['message']}\n"

    with open("logs/pool_alerts.log", "a") as f:
        f.write(log_line)
