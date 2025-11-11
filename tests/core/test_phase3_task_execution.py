"""
Phase 3: Task Execution Integration Test
Tests the complete task execution workflow with simulated tasks
"""

import sys
import time
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

def test_controller_execution_methods():
    """Test 1: Controller execution methods"""
    print("\n[TEST 1] Controller Execution Methods")
    print("=" * 60)

    try:
        from gui.controllers import GUIController
        import tkinter as tk

        # Mock main window
        class MockMainWindow:
            def __init__(self):
                self.root = tk.Tk()
                self.root.withdraw()
                self.toast = None

        main_window = MockMainWindow()
        controller = GUIController(main_window)

        # Test methods exist
        assert hasattr(controller, 'start_task_execution'), "start_task_execution method missing"
        assert hasattr(controller, 'stop_task_execution'), "stop_task_execution method missing"
        assert hasattr(controller, 'pause_task_execution'), "pause_task_execution method missing"
        assert hasattr(controller, 'resume_task_execution'), "resume_task_execution method missing"
        assert hasattr(controller, 'get_task_progress'), "get_task_progress method missing"
        assert hasattr(controller, 'generate_execution_report'), "generate_execution_report method missing"

        print("[PASS] All execution methods exist")
        print("   - start_task_execution: [OK]")
        print("   - stop_task_execution: [OK]")
        print("   - pause/resume_task_execution: [OK]")
        print("   - get_task_progress: [OK]")
        print("   - generate_execution_report: [OK]")

        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False

def test_execution_lifecycle():
    """Test 2: Complete execution lifecycle (start -> progress -> stop)"""
    print("\n[TEST 2] Execution Lifecycle")
    print("=" * 60)

    try:
        from gui.controllers import GUIController
        import tkinter as tk

        # Mock main window
        class MockMainWindow:
            def __init__(self):
                self.root = tk.Tk()
                self.root.withdraw()
                self.toast = None

        main_window = MockMainWindow()
        controller = GUIController(main_window)

        # Load sample tasks
        file_path = str(Path("01_input/sample_tasks.csv").absolute())
        load_result = controller.load_task_file(file_path)

        assert load_result['success'], "Failed to load tasks"
        tasks = load_result['tasks']
        print(f"   [OK] Loaded {len(tasks)} tasks")

        # Start execution
        success = controller.start_task_execution(tasks)
        assert success, "Failed to start execution"
        print("   [OK] Execution started")

        # Check initial progress
        time.sleep(0.5)
        progress = controller.get_task_progress()
        assert progress['total'] == len(tasks), "Total tasks mismatch"
        assert progress['is_running'], "Should be running"
        print(f"   [OK] Initial progress: {progress['total']} total tasks")

        # Wait for some tasks to complete
        time.sleep(5)
        progress = controller.get_task_progress()
        print(f"   [OK] Progress after 5s: {progress['completed']} completed, {progress['failed']} failed")
        assert progress['completed'] + progress['failed'] > 0, "No tasks completed"

        # Stop execution
        success = controller.stop_task_execution()
        assert success, "Failed to stop execution"
        print("   [OK] Execution stopped")

        # Check final progress
        time.sleep(0.5)
        progress = controller.get_task_progress()
        assert not progress['is_running'], "Should not be running"
        print(f"   [OK] Final state: {progress['completed']} completed, {progress['failed']} failed")

        print("[PASS] Execution lifecycle completed successfully")
        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False

def test_pause_resume():
    """Test 3: Pause and resume functionality"""
    print("\n[TEST 3] Pause and Resume")
    print("=" * 60)

    try:
        from gui.controllers import GUIController
        import tkinter as tk

        # Mock main window
        class MockMainWindow:
            def __init__(self):
                self.root = tk.Tk()
                self.root.withdraw()
                self.toast = None

        main_window = MockMainWindow()
        controller = GUIController(main_window)

        # Load sample tasks
        file_path = str(Path("01_input/sample_tasks.csv").absolute())
        load_result = controller.load_task_file(file_path)
        tasks = load_result['tasks']

        # Start execution
        controller.start_task_execution(tasks)
        time.sleep(2)
        print("   [OK] Execution started")

        # Pause
        success = controller.pause_task_execution()
        assert success, "Failed to pause"
        progress = controller.get_task_progress()
        assert progress['is_paused'], "Should be paused"
        print("   [OK] Execution paused")

        # Check that execution is paused (allow currently running task to complete)
        # Note: Pause prevents NEW tasks from starting, but current task finishes
        completed_before = progress['completed']
        in_progress_before = progress['in_progress']
        time.sleep(2)
        progress = controller.get_task_progress()

        # Allow for 1 task to complete if it was already in progress
        max_completed = completed_before + in_progress_before
        assert progress['completed'] <= max_completed, f"Too many tasks completed while paused: {progress['completed']} > {max_completed}"
        assert progress['in_progress'] == 0, "Should have no tasks in progress after pause"
        print("   [OK] Pause working correctly (current task finished, no new tasks started)")

        # Resume
        success = controller.resume_task_execution()
        assert success, "Failed to resume"
        progress = controller.get_task_progress()
        assert not progress['is_paused'], "Should not be paused"
        print("   [OK] Execution resumed")

        # Check that execution continues
        time.sleep(2)
        progress = controller.get_task_progress()
        assert progress['completed'] > completed_before, "No tasks completed after resume"
        print("   [OK] Tasks completed after resume")

        # Stop
        controller.stop_task_execution()
        print("[PASS] Pause/resume functionality working")
        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False

def test_execution_report():
    """Test 4: Execution report generation"""
    print("\n[TEST 4] Execution Report")
    print("=" * 60)

    try:
        from gui.controllers import GUIController
        import tkinter as tk

        # Mock main window
        class MockMainWindow:
            def __init__(self):
                self.root = tk.Tk()
                self.root.withdraw()
                self.toast = None

        main_window = MockMainWindow()
        controller = GUIController(main_window)

        # Load and execute tasks
        file_path = str(Path("01_input/sample_tasks.csv").absolute())
        load_result = controller.load_task_file(file_path)
        tasks = load_result['tasks']

        # Start and run to completion
        controller.start_task_execution(tasks)
        print("   [OK] Execution started")

        # Wait for completion (max 30 seconds for 5 tasks)
        max_wait = 30
        start_time = time.time()
        while time.time() - start_time < max_wait:
            progress = controller.get_task_progress()
            if not progress['is_running']:
                break
            time.sleep(1)

        print(f"   [OK] Execution completed in {time.time() - start_time:.1f}s")

        # Generate report
        report = controller.generate_execution_report()
        assert report['success'], "Report generation failed"

        summary = report['summary']
        assert 'total_tasks' in summary, "Missing total_tasks"
        assert 'completed' in summary, "Missing completed"
        assert 'failed' in summary, "Missing failed"
        assert 'success_rate' in summary, "Missing success_rate"
        assert 'duration_seconds' in summary, "Missing duration"

        print("   [OK] Report generated successfully")
        print(f"   - Total tasks: {summary['total_tasks']}")
        print(f"   - Completed: {summary['completed']}")
        print(f"   - Failed: {summary['failed']}")
        print(f"   - Success rate: {summary['success_rate']:.1f}%")
        print(f"   - Duration: {summary['duration_seconds']:.1f}s")

        print("[PASS] Execution report generated")
        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False

def test_progress_tracking():
    """Test 5: Real-time progress tracking"""
    print("\n[TEST 5] Real-time Progress Tracking")
    print("=" * 60)

    try:
        from gui.controllers import GUIController
        import tkinter as tk

        # Mock main window
        class MockMainWindow:
            def __init__(self):
                self.root = tk.Tk()
                self.root.withdraw()
                self.toast = None

        main_window = MockMainWindow()
        controller = GUIController(main_window)

        # Load tasks
        file_path = str(Path("01_input/sample_tasks.csv").absolute())
        load_result = controller.load_task_file(file_path)
        tasks = load_result['tasks']

        # Start execution
        controller.start_task_execution(tasks)

        # Track progress over time
        print("   [OK] Monitoring progress...")
        prev_completed = 0
        for i in range(10):
            time.sleep(1)
            progress = controller.get_task_progress()

            if progress['completed'] != prev_completed:
                print(f"   - After {i+1}s: {progress['completed']}/{progress['total']} completed, "
                      f"{progress['in_progress']} in progress, {progress['pending']} pending")
                prev_completed = progress['completed']

            if not progress['is_running']:
                print("   [OK] Execution completed")
                break

        # Verify task status updates
        for task in tasks:
            assert 'status' in task, "Task should have status"
            assert task['status'] in ['success', 'failed', 'pending', 'running'], f"Invalid status: {task['status']}"

        print("[PASS] Progress tracking working correctly")
        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False

def run_all_tests():
    """Run all Phase 3 integration tests"""
    print("\n" + "=" * 60)
    print("PHASE 3 TASK EXECUTION INTEGRATION TEST")
    print("=" * 60)

    tests = [
        ("Controller Execution Methods", test_controller_execution_methods),
        ("Execution Lifecycle", test_execution_lifecycle),
        ("Pause and Resume", test_pause_resume),
        ("Execution Report", test_execution_report),
        ("Real-time Progress Tracking", test_progress_tracking),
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
        print("\n[SUCCESS] All Phase 3 integration tests passed!")
        print("\n[OK] Task Execution Integration Complete:")
        print("  - Start/Stop execution: [OK]")
        print("  - Real-time progress monitoring: [OK]")
        print("  - Task status updates: [OK]")
        print("  - Pause/Resume functionality: [OK]")
        print("  - Execution report generation: [OK]")
        print("\n[OK] Ready for:")
        print("  - Manual GUI testing (run: python run_gui.py)")
        print("  - Phase 4: YouTube Automation Integration")
    else:
        print(f"\n[WARNING] {total_count - passed_count} test(s) failed")
        print("Review errors above before proceeding")

    return passed_count == total_count

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
