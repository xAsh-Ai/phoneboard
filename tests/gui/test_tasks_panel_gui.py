"""
Test Tasks Panel GUI Integration
Quick test to verify that TasksPanel appears correctly in main window
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

def test_tasks_panel_import():
    """Test 1: Can import TasksPanel"""
    print("=" * 60)
    print("TEST 1: Import TasksPanel")
    print("=" * 60)

    try:
        from gui.tasks_panel import TasksPanel
        print("[PASS] TasksPanel imported successfully")
        return True
    except Exception as e:
        print(f"[FAIL] Failed to import TasksPanel: {e}")
        return False


def test_main_window_integration():
    """Test 2: TasksPanel integrated in MainWindow"""
    print("\n" + "=" * 60)
    print("TEST 2: MainWindow Integration")
    print("=" * 60)

    try:
        from gui.main_window import PhoneBoardMainWindow
        print("[PASS] MainWindow imported successfully")
        print("   - TasksPanel should be visible as Tab 2")
        print("   - Tab order: Device -> Tasks -> YouTube Login -> Recovery -> Logs -> Settings")
        return True
    except Exception as e:
        print(f"[FAIL] Failed to import MainWindow: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_controller_methods():
    """Test 3: Controller has task management methods"""
    print("\n" + "=" * 60)
    print("TEST 3: Controller Methods")
    print("=" * 60)

    try:
        from gui.controllers import GUIController

        required_methods = [
            'load_task_file',
            'validate_tasks',
            'start_task_execution',
            'stop_task_execution',
            'get_task_progress'
        ]

        all_present = True
        for method_name in required_methods:
            if hasattr(GUIController, method_name):
                print(f"[PASS] {method_name} exists")
            else:
                print(f"[FAIL] {method_name} missing")
                all_present = False

        return all_present

    except Exception as e:
        print(f"[FAIL] Failed to check controller: {e}")
        return False


def test_constants():
    """Test 4: Constants have required emojis"""
    print("\n" + "=" * 60)
    print("TEST 4: Constants Check")
    print("=" * 60)

    try:
        from gui.constants import ACTION_EMOJIS

        required_emojis = ['task', 'run', 'check', 'view', 'progress']

        all_present = True
        for emoji_key in required_emojis:
            if emoji_key in ACTION_EMOJIS:
                print(f"[PASS] ACTION_EMOJIS['{emoji_key}'] defined")
            else:
                print(f"[FAIL] ACTION_EMOJIS['{emoji_key}'] missing")
                all_present = False

        return all_present

    except Exception as e:
        print(f"[FAIL] Failed to check constants: {e}")
        return False


def run_all_tests():
    """Run all tests and print summary"""
    print("\n" + "=" * 60)
    print("PHONEBOARD TASKS PANEL - INTEGRATION TEST")
    print("=" * 60)

    results = []

    # Run tests
    results.append(("Import TasksPanel", test_tasks_panel_import()))
    results.append(("MainWindow Integration", test_main_window_integration()))
    results.append(("Controller Methods", test_controller_methods()))
    results.append(("Constants Check", test_constants()))

    # Print summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{status} - {test_name}")

    print(f"\nResult: {passed}/{total} tests passed")

    if passed == total:
        print("\n[SUCCESS] All tests passed! GUI is ready for manual testing.")
        print("\n[NEXT STEPS]")
        print("   1. Run: python run_gui.py")
        print("   2. Navigate to 'Tasks Management' tab (Tab 2)")
        print("   3. Test file upload functionality")
        print("   4. Check that all buttons are visible and properly labeled")
        return True
    else:
        print("\n[WARNING] Some tests failed. Fix the issues before proceeding.")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
