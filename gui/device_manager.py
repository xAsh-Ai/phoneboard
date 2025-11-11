"""
Device Manager for Multi-Device Orchestration

Manages pool of Android devices for YouTube task execution:
- Device scanning via ADB
- Round-robin device assignment
- Device status tracking (IDLE, BUSY, ERROR, OFFLINE)
- Device cooldown management for rate limiting
"""

from enum import Enum
from queue import Queue
from typing import Dict, List, Optional
import subprocess
import time
import logging
from pathlib import Path


class DeviceStatus(Enum):
    """Device status enumeration"""
    IDLE = "idle"           # Available for tasks
    BUSY = "busy"           # Currently executing a task
    ERROR = "error"         # In error state, needs recovery
    OFFLINE = "offline"     # Device disconnected


class DeviceInfo:
    """Information about a managed device"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.status = DeviceStatus.IDLE
        self.current_task_id: Optional[int] = None
        self.last_used: float = 0.0
        self.error_count: int = 0
        self.cooldown_until: float = 0.0  # Timestamp when cooldown expires

    def is_available(self) -> bool:
        """Check if device is available for assignment"""
        current_time = time.time()
        return (
            self.status == DeviceStatus.IDLE and
            current_time >= self.cooldown_until
        )

    def set_cooldown(self, seconds: float):
        """Set device cooldown (e.g., after rate limiting)"""
        self.cooldown_until = time.time() + seconds


class DeviceManager:
    """
    Manages pool of Android devices for task execution

    Features:
    - Automatic device discovery via ADB
    - Round-robin device assignment
    - Status tracking and health monitoring
    - Rate limit cooldown management
    """

    def __init__(self, adb_path: Optional[str] = None):
        """
        Initialize DeviceManager

        Args:
            adb_path: Path to ADB executable (auto-detected if None)
        """
        self.devices: Dict[str, DeviceInfo] = {}
        self.available_queue: Queue[str] = Queue()
        self.adb_path = adb_path or self._find_adb()
        self.logger = logging.getLogger(__name__)

    def _find_adb(self) -> str:
        """
        Find ADB executable path

        Checks common locations:
        - System PATH
        - Laixi installation (Windows)
        - Android SDK default locations

        Returns:
            str: Path to ADB executable

        Raises:
            RuntimeError: If ADB not found
        """
        # Check system PATH
        try:
            result = subprocess.run(
                ["adb", "version"],
                capture_output=True,
                text=True,
                timeout=3
            )
            if result.returncode == 0:
                return "adb"
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

        # Check Laixi installation (Windows)
        laixi_path = Path(r"C:\Program Files\Laixi\tools\platform-tools\adb.exe")
        if laixi_path.exists():
            return str(laixi_path)

        # Check common Android SDK locations
        sdk_paths = [
            Path.home() / "AppData/Local/Android/Sdk/platform-tools/adb.exe",  # Windows
            Path.home() / "Library/Android/sdk/platform-tools/adb",  # macOS
            Path.home() / "Android/Sdk/platform-tools/adb",  # Linux
        ]

        for sdk_path in sdk_paths:
            if sdk_path.exists():
                return str(sdk_path)

        raise RuntimeError(
            "ADB not found. Please install Android SDK platform-tools or Laixi"
        )

    def scan_devices(self) -> List[str]:
        """
        Scan for connected Android devices using ADB

        Returns:
            List[str]: List of device serial numbers
        """
        try:
            result = subprocess.run(
                [self.adb_path, "devices"],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode != 0:
                self.logger.error(f"ADB devices command failed: {result.stderr}")
                return []

            # Parse output: "device_id\tdevice"
            device_ids = []
            for line in result.stdout.strip().split('\n')[1:]:  # Skip header
                if '\t' in line:
                    device_id, status = line.split('\t')
                    if status.strip() == 'device':
                        device_ids.append(device_id.strip())

            # Update internal device registry
            self._update_device_registry(device_ids)

            self.logger.info(f"Scanned {len(device_ids)} connected devices")
            return device_ids

        except subprocess.TimeoutExpired:
            self.logger.error("ADB devices command timed out")
            return []
        except Exception as e:
            self.logger.error(f"Error scanning devices: {e}")
            return []

    def _update_device_registry(self, detected_devices: List[str]):
        """
        Update internal device registry based on scan results

        Args:
            detected_devices: List of currently connected device IDs
        """
        # Mark disconnected devices as OFFLINE
        for device_id in list(self.devices.keys()):
            if device_id not in detected_devices:
                if self.devices[device_id].status != DeviceStatus.OFFLINE:
                    self.logger.warning(f"Device {device_id} went OFFLINE")
                    self.devices[device_id].status = DeviceStatus.OFFLINE

        # Add newly detected devices
        for device_id in detected_devices:
            if device_id not in self.devices:
                self.logger.info(f"New device detected: {device_id}")
                self.devices[device_id] = DeviceInfo(device_id)
                self.available_queue.put(device_id)
            elif self.devices[device_id].status == DeviceStatus.OFFLINE:
                # Device reconnected
                self.logger.info(f"Device {device_id} reconnected")
                self.devices[device_id].status = DeviceStatus.IDLE
                self.available_queue.put(device_id)

    def assign_device(self, timeout: float = 5.0) -> Optional[str]:
        """
        Assign next available device for task execution

        Uses round-robin assignment with cooldown support.

        Args:
            timeout: Maximum wait time for device (seconds)

        Returns:
            Optional[str]: Device ID if available, None otherwise
        """
        start_time = time.time()

        while time.time() - start_time < timeout:
            # Try to get device from queue (non-blocking)
            if not self.available_queue.empty():
                device_id = self.available_queue.get_nowait()

                # Check if device is still available (not in cooldown)
                if device_id in self.devices:
                    device_info = self.devices[device_id]

                    if device_info.is_available():
                        # Mark device as busy
                        device_info.status = DeviceStatus.BUSY
                        device_info.last_used = time.time()

                        self.logger.debug(f"Assigned device: {device_id}")
                        return device_id
                    else:
                        # Device in cooldown or not idle - re-queue
                        if device_info.status == DeviceStatus.IDLE:
                            # Still in cooldown, re-queue for later
                            self.available_queue.put(device_id)

            # No device available, wait briefly
            time.sleep(0.1)

        self.logger.warning("No devices available within timeout")
        return None

    def release_device(self, device_id: str, success: bool = True):
        """
        Release device after task completion

        Args:
            device_id: Device to release
            success: Whether task completed successfully
        """
        if device_id not in self.devices:
            self.logger.error(f"Cannot release unknown device: {device_id}")
            return

        device_info = self.devices[device_id]
        device_info.current_task_id = None

        if success:
            # Task succeeded - mark idle and re-queue
            device_info.status = DeviceStatus.IDLE
            device_info.error_count = 0
            self.available_queue.put(device_id)
            self.logger.debug(f"Released device: {device_id}")
        else:
            # Task failed - increment error count
            device_info.error_count += 1

            if device_info.error_count >= 3:
                # Too many errors - mark as ERROR state
                device_info.status = DeviceStatus.ERROR
                self.logger.error(
                    f"Device {device_id} marked as ERROR after {device_info.error_count} failures"
                )
            else:
                # Allow retry with cooldown
                device_info.status = DeviceStatus.IDLE
                device_info.set_cooldown(30)  # 30 second cooldown
                self.available_queue.put(device_id)
                self.logger.warning(
                    f"Device {device_id} released with cooldown after failure"
                )

    def set_device_cooldown(self, device_id: str, seconds: float):
        """
        Set device cooldown (e.g., after rate limiting detection)

        Args:
            device_id: Device to set cooldown for
            seconds: Cooldown duration
        """
        if device_id in self.devices:
            self.devices[device_id].set_cooldown(seconds)
            self.logger.info(f"Device {device_id} cooldown set: {seconds}s")

    def get_device_status(self, device_id: str) -> Optional[DeviceStatus]:
        """
        Get current device status

        Args:
            device_id: Device to query

        Returns:
            Optional[DeviceStatus]: Device status or None if unknown
        """
        if device_id in self.devices:
            return self.devices[device_id].status
        return None

    def get_available_count(self) -> int:
        """
        Get count of available devices (idle and not in cooldown)

        Returns:
            int: Number of available devices
        """
        return sum(
            1 for device in self.devices.values()
            if device.is_available()
        )

    def get_device_stats(self) -> Dict[str, int]:
        """
        Get device statistics

        Returns:
            Dict[str, int]: Status counts by device state
        """
        stats = {
            'total': len(self.devices),
            'idle': 0,
            'busy': 0,
            'error': 0,
            'offline': 0,
            'available': 0
        }

        for device in self.devices.values():
            if device.status == DeviceStatus.IDLE:
                stats['idle'] += 1
            elif device.status == DeviceStatus.BUSY:
                stats['busy'] += 1
            elif device.status == DeviceStatus.ERROR:
                stats['error'] += 1
            elif device.status == DeviceStatus.OFFLINE:
                stats['offline'] += 1

            if device.is_available():
                stats['available'] += 1

        return stats

    def reset_device_errors(self, device_id: str):
        """
        Reset device error count and status (manual recovery)

        Args:
            device_id: Device to reset
        """
        if device_id in self.devices:
            device_info = self.devices[device_id]
            device_info.error_count = 0
            device_info.cooldown_until = 0.0

            if device_info.status == DeviceStatus.ERROR:
                device_info.status = DeviceStatus.IDLE
                self.available_queue.put(device_id)
                self.logger.info(f"Device {device_id} errors reset - now IDLE")
