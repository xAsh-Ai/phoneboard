"""
Phase 4: Unit Tests for DeviceManager

Tests device pool management, assignment, and error handling
"""

import sys
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from gui.device_manager import DeviceManager, DeviceStatus, DeviceInfo


class TestDeviceInfo(unittest.TestCase):
    """Test DeviceInfo class"""

    def test_device_info_creation(self):
        """Test DeviceInfo initialization"""
        device = DeviceInfo("device_001")

        self.assertEqual(device.device_id, "device_001")
        self.assertEqual(device.status, DeviceStatus.IDLE)
        self.assertIsNone(device.current_task_id)
        self.assertEqual(device.error_count, 0)
        self.assertEqual(device.cooldown_until, 0.0)

    def test_is_available_idle_no_cooldown(self):
        """Test device is available when idle with no cooldown"""
        device = DeviceInfo("device_001")

        self.assertTrue(device.is_available())

    def test_is_available_busy(self):
        """Test device is not available when busy"""
        device = DeviceInfo("device_001")
        device.status = DeviceStatus.BUSY

        self.assertFalse(device.is_available())

    def test_is_available_with_cooldown(self):
        """Test device is not available during cooldown"""
        device = DeviceInfo("device_001")
        device.set_cooldown(5)  # 5 second cooldown

        self.assertFalse(device.is_available())

        # Wait for cooldown to expire
        time.sleep(5.1)
        self.assertTrue(device.is_available())


class TestDeviceManager(unittest.TestCase):
    """Test DeviceManager class"""

    @patch('gui.device_manager.subprocess.run')
    def test_scan_devices_success(self, mock_run):
        """Test successful device scanning"""
        # Mock adb devices output
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = """List of devices attached
98891a424446354950\tdevice
988919484344525849\tdevice
"""
        mock_run.return_value = mock_result

        manager = DeviceManager()
        devices = manager.scan_devices()

        self.assertEqual(len(devices), 2)
        self.assertIn("98891a424446354950", devices)
        self.assertIn("988919484344525849", devices)

        # Check internal registry
        self.assertEqual(len(manager.devices), 2)
        self.assertEqual(manager.devices["98891a424446354950"].status, DeviceStatus.IDLE)

    @patch('gui.device_manager.subprocess.run')
    def test_scan_devices_empty(self, mock_run):
        """Test scanning with no devices connected"""
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "List of devices attached\n"
        mock_run.return_value = mock_result

        manager = DeviceManager()
        devices = manager.scan_devices()

        self.assertEqual(len(devices), 0)
        self.assertEqual(len(manager.devices), 0)

    @patch('gui.device_manager.subprocess.run')
    def test_scan_devices_offline_detection(self, mock_run):
        """Test detection of disconnected devices"""
        # Initial scan with 2 devices
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = """List of devices attached
device_001\tdevice
device_002\tdevice
"""
        mock_run.return_value = mock_result

        manager = DeviceManager()
        manager.scan_devices()

        # Second scan with only 1 device (device_002 disconnected)
        mock_result.stdout = """List of devices attached
device_001\tdevice
"""
        manager.scan_devices()

        # Check that device_002 is marked OFFLINE
        self.assertEqual(manager.devices["device_002"].status, DeviceStatus.OFFLINE)

    @patch('gui.device_manager.subprocess.run')
    def test_assign_device_success(self, mock_run):
        """Test successful device assignment"""
        # Mock scan results
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = """List of devices attached
device_001\tdevice
"""
        mock_run.return_value = mock_result

        manager = DeviceManager()
        manager.scan_devices()

        # Assign device
        device_id = manager.assign_device(timeout=1.0)

        self.assertEqual(device_id, "device_001")
        self.assertEqual(manager.devices["device_001"].status, DeviceStatus.BUSY)

    @patch('gui.device_manager.subprocess.run')
    def test_assign_device_no_available(self, mock_run):
        """Test device assignment when no devices available"""
        manager = DeviceManager()

        # Try to assign with no devices
        device_id = manager.assign_device(timeout=0.5)

        self.assertIsNone(device_id)

    @patch('gui.device_manager.subprocess.run')
    def test_release_device_success(self, mock_run):
        """Test releasing device after successful task"""
        # Setup
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = """List of devices attached
device_001\tdevice
"""
        mock_run.return_value = mock_result

        manager = DeviceManager()
        manager.scan_devices()
        device_id = manager.assign_device()

        # Release device
        manager.release_device(device_id, success=True)

        # Check device is back to IDLE
        self.assertEqual(manager.devices[device_id].status, DeviceStatus.IDLE)
        self.assertEqual(manager.devices[device_id].error_count, 0)

    @patch('gui.device_manager.subprocess.run')
    def test_release_device_failure_with_retry(self, mock_run):
        """Test releasing device after failed task with retry"""
        # Setup
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = """List of devices attached
device_001\tdevice
"""
        mock_run.return_value = mock_result

        manager = DeviceManager()
        manager.scan_devices()
        device_id = manager.assign_device()

        # Release device with failure (1st time)
        manager.release_device(device_id, success=False)

        # Check device is IDLE but has error count
        self.assertEqual(manager.devices[device_id].status, DeviceStatus.IDLE)
        self.assertEqual(manager.devices[device_id].error_count, 1)

    @patch('gui.device_manager.subprocess.run')
    @patch('gui.device_manager.time.time')
    def test_release_device_too_many_errors(self, mock_time, mock_run):
        """Test device marked as ERROR after too many failures"""
        # Setup
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = """List of devices attached
device_001\tdevice
"""
        mock_run.return_value = mock_result
        
        # Mock time to bypass cooldown checks
        mock_time.return_value = 0.0

        manager = DeviceManager()
        manager.scan_devices()

        # Simulate 3 consecutive failures
        for i in range(3):
            # Advance time to bypass cooldown from previous failure
            mock_time.return_value = float(i * 35)  # 35 seconds > 30 second cooldown
            
            device_id = manager.assign_device(timeout=0.2)
            if device_id:  # Only release if assignment succeeded
                manager.release_device(device_id, success=False)

        # Check device is marked ERROR
        self.assertEqual(manager.devices["device_001"].status, DeviceStatus.ERROR)
        self.assertEqual(manager.devices["device_001"].error_count, 3)

    @patch('gui.device_manager.subprocess.run')
    def test_set_device_cooldown(self, mock_run):
        """Test setting device cooldown"""
        # Setup
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = """List of devices attached
device_001\tdevice
"""
        mock_run.return_value = mock_result

        manager = DeviceManager()
        manager.scan_devices()

        # Set cooldown
        manager.set_device_cooldown("device_001", 2.0)

        # Check device is not available
        self.assertFalse(manager.devices["device_001"].is_available())

        # Wait for cooldown
        time.sleep(2.1)
        self.assertTrue(manager.devices["device_001"].is_available())

    @patch('gui.device_manager.subprocess.run')
    def test_get_device_stats(self, mock_run):
        """Test device statistics"""
        # Setup with 3 devices
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = """List of devices attached
device_001\tdevice
device_002\tdevice
device_003\tdevice
"""
        mock_run.return_value = mock_result

        manager = DeviceManager()
        manager.scan_devices()

        # Assign one device
        manager.assign_device()

        # Get stats
        stats = manager.get_device_stats()

        self.assertEqual(stats['total'], 3)
        self.assertEqual(stats['busy'], 1)
        self.assertEqual(stats['idle'], 2)
        self.assertEqual(stats['available'], 2)


class TestRoundRobinAssignment(unittest.TestCase):
    """Test round-robin device assignment"""

    @patch('gui.device_manager.subprocess.run')
    def test_round_robin_assignment(self, mock_run):
        """Test that devices are assigned in round-robin fashion"""
        # Setup with 3 devices
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = """List of devices attached
device_001\tdevice
device_002\tdevice
device_003\tdevice
"""
        mock_run.return_value = mock_result

        manager = DeviceManager()
        manager.scan_devices()

        # Assign and release 3 times to test round-robin
        assigned_order = []

        for _ in range(3):
            device_id = manager.assign_device()
            assigned_order.append(device_id)
            manager.release_device(device_id, success=True)

        # Check all 3 devices were used
        self.assertEqual(len(set(assigned_order)), 3)


def run_unit_tests():
    """Run all Phase 4 unit tests"""
    print("\n" + "=" * 60)
    print("PHASE 4 UNIT TESTS - DeviceManager")
    print("=" * 60)

    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add test cases
    suite.addTests(loader.loadTestsFromTestCase(TestDeviceInfo))
    suite.addTests(loader.loadTestsFromTestCase(TestDeviceManager))
    suite.addTests(loader.loadTestsFromTestCase(TestRoundRobinAssignment))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Summary
    print("\n" + "=" * 60)
    print(f"RESULT: {result.testsRun - len(result.failures) - len(result.errors)}/{result.testsRun} tests passed")
    print("=" * 60)

    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_unit_tests()
    sys.exit(0 if success else 1)
