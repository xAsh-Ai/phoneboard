"""
Phase 2 Complete Integration Test
Automated tests for all Phase 2 functionality
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

def test_valid_file_validation():
    """Test 1: Validate valid sample file"""
    print("\n[TEST 1] Valid File Validation")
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

        # Validate sample file
        file_path = str(Path("01_input/sample_tasks.csv").absolute())
        result = controller.validate_tasks(file_path)

        # Verify results
        assert result['success'], "Validation process should succeed"
        assert result['is_valid'], "File should be valid"
        assert result['total_tasks'] == 5, f"Expected 5 tasks, got {result['total_tasks']}"
        assert len(result['errors']) == 0, f"Expected 0 errors, got {len(result['errors'])}"

        print("[PASS] Valid file validated successfully")
        print(f"   - Total tasks: {result['total_tasks']}")
        print(f"   - Errors: {len(result['errors'])}")
        print(f"   - Warnings: {len(result['warnings'])}")

        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False

def test_invalid_file_validation():
    """Test 2: Validate invalid file with missing columns"""
    print("\n[TEST 2] Invalid File Validation")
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

        # Validate invalid file
        file_path = str(Path("01_input/invalid_test.csv").absolute())
        result = controller.validate_tasks(file_path)

        # Verify results
        assert result['success'], "Validation process should complete (even if invalid)"
        assert not result['is_valid'], "File should be invalid"
        assert len(result['errors']) > 0, "Should have validation errors"

        # Check for missing column error
        has_missing_col_error = any('필수 컬럼 누락' in err for err in result['errors'])
        assert has_missing_col_error, "Should detect missing required columns"

        print(f"[PASS] Invalid file correctly rejected")
        print(f"   - Is valid: {result['is_valid']}")
        print(f"   - Errors found: {len(result['errors'])}")
        print(f"   - First error: {result['errors'][0][:50]}...")

        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False

def test_load_and_validate_workflow():
    """Test 3: Complete load + validate workflow"""
    print("\n[TEST 3] Load and Validate Workflow")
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

        file_path = str(Path("01_input/sample_tasks.csv").absolute())

        # Step 1: Validate
        val_result = controller.validate_tasks(file_path)
        assert val_result['is_valid'], "File should be valid"
        print(f"   [OK] Validation passed: {val_result['total_tasks']} tasks")

        # Step 2: Load
        load_result = controller.load_task_file(file_path)
        assert load_result['success'], "Load should succeed"
        assert len(load_result['tasks']) == 5, "Should load 5 tasks"
        print(f"   [OK] Loading passed: {len(load_result['tasks'])} tasks loaded")

        # Step 3: Verify task structure
        first_task = load_result['tasks'][0]
        required_keys = ['id', 'videoUrl', 'accountId', 'comment', 'replyMode', 'note', 'status', 'videoId']
        for key in required_keys:
            assert key in first_task, f"Task should have '{key}' field"
        print("   [OK] Task structure validated")

        # Step 4: Verify video ID extraction
        assert first_task['videoId'] == 'dQw4w9WgXcQ', f"Video ID should be extracted correctly"
        print(f"   [OK] Video ID extraction: {first_task['videoId']}")

        print(f"[PASS] Complete workflow validated successfully")

        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False

def test_error_handling():
    """Test 4: Error handling for non-existent files"""
    print("\n[TEST 4] Error Handling - Non-existent File")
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

        # Try to load non-existent file
        file_path = "01_input/does_not_exist.csv"
        result = controller.load_task_file(file_path)

        # Verify error handling
        assert not result['success'], "Should fail for non-existent file"
        assert 'error' in result, "Should include error message"
        assert '찾을 수 없습니다' in result['error'], "Error should mention file not found"

        print(f"[PASS] Non-existent file handled correctly")
        print(f"   - Success: {result['success']}")
        print(f"   - Error: {result['error'][:50]}...")

        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False

def test_duplicate_warning():
    """Test 5: Duplicate task detection (warning)"""
    print("\n[TEST 5] Duplicate Task Warning")
    print("=" * 60)

    try:
        # Create file with duplicate tasks
        dup_file = Path("01_input/duplicate_test.csv")
        with open(dup_file, 'w', encoding='utf-8') as f:
            f.write("videoUrl,accountId,comment,replyMode,note\n")
            f.write("https://youtu.be/ABC123,acc1,댓글,comment,노트\n")
            f.write("https://youtu.be/ABC123,acc1,댓글,comment,노트\n")  # Duplicate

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

        # Validate file with duplicates
        result = controller.validate_tasks(str(dup_file.absolute()))

        # Verify warning
        assert result['success'], "Validation should complete"
        assert result['is_valid'], "Duplicates should only generate warnings"
        assert len(result['warnings']) > 0, "Should have warnings"

        has_dup_warning = any('중복' in warn for warn in result['warnings'])
        assert has_dup_warning, "Should detect duplicate tasks"

        print(f"[PASS] Duplicate detection working")
        print(f"   - Warnings: {len(result['warnings'])}")
        print(f"   - Warning message: {result['warnings'][0][:50]}...")

        # Cleanup
        dup_file.unlink()

        return True

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False

def run_all_tests():
    """Run all Phase 2 integration tests"""
    print("\n" + "=" * 60)
    print("PHASE 2 COMPLETE INTEGRATION TEST")
    print("=" * 60)

    tests = [
        ("Valid File Validation", test_valid_file_validation),
        ("Invalid File Validation", test_invalid_file_validation),
        ("Load and Validate Workflow", test_load_and_validate_workflow),
        ("Error Handling", test_error_handling),
        ("Duplicate Warning", test_duplicate_warning),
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
        print("\n[SUCCESS] All Phase 2 integration tests passed!")
        print("\n[OK] Backend Integration Complete:")
        print("  - File loading with pandas: [OK]")
        print("  - Schema validation: [OK]")
        print("  - Error handling: [OK]")
        print("  - Video ID extraction: [OK]")
        print("  - Duplicate detection: [OK]")
        print("\n[OK] Ready for:")
        print("  - Manual GUI testing (run: python test_phase2_gui_integration.py)")
        print("  - Phase 3: Task Execution Integration")
    else:
        print(f"\n[WARNING] {total_count - passed_count} test(s) failed")
        print("Review errors above before proceeding")

    return passed_count == total_count

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
