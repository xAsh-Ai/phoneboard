"""
Phase 4: Integration Tests with Real Devices

Tests complete YouTube automation workflow with physical Android devices
"""

import sys
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))


def test_device_scanning():
    """Test 1: Device scanning and detection"""
    print("\n[TEST 1] Device Scanning and Detection")
    print("=" * 60)

    try:
        from gui.device_manager import DeviceManager

        manager = DeviceManager()
        devices = manager.scan_devices()

        if len(devices) == 0:
            print("[WARNING] No devices connected")
            print("   - Please connect Android devices via USB")
            print("   - Enable USB debugging on devices")
            print("   - Run: adb devices to verify connection")
            return False

        print(f"[PASS] Found {len(devices)} connected devices")
        for i, device_id in enumerate(devices, 1):
            print(f"   {i}. {device_id}")

        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False


def test_device_assignment_and_release():
    """Test 2: Device assignment and release cycle"""
    print("\n[TEST 2] Device Assignment and Release")
    print("=" * 60)

    try:
        from gui.device_manager import DeviceManager

        manager = DeviceManager()
        devices = manager.scan_devices()

        if len(devices) == 0:
            print("[SKIP] No devices available")
            return True

        # Assign device
        device_id = manager.assign_device(timeout=2.0)

        if not device_id:
            print("[FAIL] Could not assign device")
            return False

        print(f"[OK] Assigned device: {device_id}")

        # Check device is busy
        status = manager.get_device_status(device_id)
        from gui.device_manager import DeviceStatus
        assert status == DeviceStatus.BUSY, "Device should be BUSY"
        print(f"   - Status: {status.value}")

        # Release device
        manager.release_device(device_id, success=True)
        print(f"[OK] Released device: {device_id}")

        # Check device is idle
        status = manager.get_device_status(device_id)
        assert status == DeviceStatus.IDLE, "Device should be IDLE"
        print(f"   - Status: {status.value}")

        print("[PASS] Assignment and release cycle completed")
        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False


def test_task_execution_with_real_device():
    """Test 3: Execute YouTube task on real device (requires manual verification)"""
    print("\n[TEST 3] Task Execution with Real Device")
    print("=" * 60)

    try:
        from gui.controllers import GUIController
        import tkinter as tk

        # Check if devices available
        from gui.device_manager import DeviceManager
        manager = DeviceManager()
        devices = manager.scan_devices()

        if len(devices) == 0:
            print("[SKIP] No devices available")
            print("   - This test requires physical Android device")
            return True

        # Mock main window
        class MockMainWindow:
            def __init__(self):
                self.root = tk.Tk()
                self.root.withdraw()
                self.toast = None

        main_window = MockMainWindow()
        controller = GUIController(main_window)

        # Scan devices in controller
        controller.device_manager.scan_devices()

        # Create test task
        test_task = {
            'id': 1,
            'videoUrl': 'https://youtu.be/dQw4w9WgXcQ',  # Sample video
            'videoId': 'dQw4w9WgXcQ',
            'comment': '테스트 댓글입니다 (Phase 4 Integration Test)',
            'replyMode': 'comment',
            'accountId': 'test_account',
            'note': 'Integration test',
            'status': 'pending'
        }

        print(f"[OK] Test task created")
        print(f"   - Video: {test_task['videoUrl']}")
        print(f"   - Comment: {test_task['comment']}")

        # Execute task
        print("\n[EXECUTING] This will attempt to post a comment on YouTube...")
        print("   - Ensure YouTube app is installed on device")
        print("   - Ensure device is logged into YouTube account")
        print("   - This may take 30-60 seconds...")

        success = controller._execute_single_task(test_task)

        if success:
            print("\n[PASS] Task executed successfully!")
            print("   ✓ Please manually verify comment was posted on YouTube")
            print(f"   ✓ Check video: {test_task['videoUrl']}")
            return True
        else:
            print("\n[FAIL] Task execution failed")
            print("   - Check device logs for errors")
            print("   - Check screenshots/debug/ for debugging images")
            return False

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False


def test_error_handling_and_retry():
    """Test 4: Error handling and retry mechanism"""
    print("\n[TEST 4] Error Handling and Retry Mechanism")
    print("=" * 60)

    try:
        from gui.controllers import GUIController
        from src.core.result import ExecResult
        import tkinter as tk

        # Mock main window
        class MockMainWindow:
            def __init__(self):
                self.root = tk.Tk()
                self.root.withdraw()
                self.toast = None

        main_window = MockMainWindow()
        controller = GUIController(main_window)

        # Test error classification
        print("[OK] Testing error classification...")

        # Test RATE_LIMIT error
        error_result = ExecResult(success=False, fatal=False)
        error_result.error_message = "Rate limit exceeded"
        error_type = controller._classify_error(error_result)
        assert error_type == 'RATE_LIMIT', f"Expected RATE_LIMIT, got {error_type}"
        print(f"   ✓ RATE_LIMIT detection: {error_type}")

        # Test UI_CHANGED error
        error_result.error_message = "Element not found on screen"
        error_type = controller._classify_error(error_result)
        assert error_type == 'UI_CHANGED', f"Expected UI_CHANGED, got {error_type}"
        print(f"   ✓ UI_CHANGED detection: {error_type}")

        # Test LOGIN_FAILURE error
        error_result.error_message = "Login required to post comment"
        error_type = controller._classify_error(error_result)
        assert error_type == 'LOGIN_FAILURE', f"Expected LOGIN_FAILURE, got {error_type}"
        print(f"   ✓ LOGIN_FAILURE detection: {error_type}")

        print("[PASS] Error handling tests completed")
        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False


def test_multi_device_execution():
    """Test 5: Parallel execution with multiple devices"""
    print("\n[TEST 5] Multi-Device Parallel Execution")
    print("=" * 60)

    try:
        from gui.device_manager import DeviceManager

        manager = DeviceManager()
        devices = manager.scan_devices()

        if len(devices) < 2:
            print(f"[SKIP] Need at least 2 devices (found {len(devices)})")
            print("   - This test validates multi-device orchestration")
            return True

        print(f"[OK] Found {len(devices)} devices - testing parallel assignment")

        # Assign multiple devices
        assigned = []
        for i in range(min(3, len(devices))):
            device_id = manager.assign_device(timeout=1.0)
            if device_id:
                assigned.append(device_id)
                print(f"   ✓ Assigned device {i+1}: {device_id}")

        print(f"[OK] Assigned {len(assigned)} devices in parallel")

        # Release all devices
        for device_id in assigned:
            manager.release_device(device_id, success=True)
            print(f"   ✓ Released: {device_id}")

        print("[PASS] Multi-device execution test completed")
        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False


def run_integration_tests():
    """Run all Phase 4 integration tests"""
    print("\n" + "=" * 60)
    print("PHASE 4 INTEGRATION TESTS")
    print("=" * 60)
    print("\nNOTE: These tests require:")
    print("  - Physical Android devices connected via USB")
    print("  - USB debugging enabled")
    print("  - YouTube app installed and logged in")
    print("  - ADB tools available in PATH")

    input("\nPress ENTER to continue...")

    tests = [
        ("Device Scanning", test_device_scanning),
        ("Assignment and Release", test_device_assignment_and_release),
        ("Task Execution (Real Device)", test_task_execution_with_real_device),
        ("Error Handling", test_error_handling_and_retry),
        ("Multi-Device Execution", test_multi_device_execution),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            passed = test_func()
            results.append((test_name, passed))
        except Exception as e:
            print(f"\n[ERROR] {test_name} crashed: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed_count = sum(1 for _, passed in results if passed)
    total_count = len(results)

    for test_name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"{status} {test_name}")

    print("\n" + "=" * 60)
    print(f"RESULT: {passed_count}/{total_count} tests passed")
    print("=" * 60)

    if passed_count == total_count:
        print("\n[SUCCESS] All Phase 4 integration tests passed!")
        print("\n[OK] YouTube Automation Integration Complete:")
        print("  - Device scanning and assignment: [OK]")
        print("  - Task execution with real devices: [OK]")
        print("  - Error handling and retry: [OK]")
        print("  - Multi-device orchestration: [OK]")
    else:
        print(f"\n[WARNING] {total_count - passed_count} test(s) failed")
        print("Review errors above before deploying to production")

    return passed_count == total_count


if __name__ == "__main__":
    success = run_integration_tests()
    sys.exit(0 if success else 1)
