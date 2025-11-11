"""
Phase 2 Integration Test: Task File Loading & Validation
Tests real file loading, schema validation, and error handling
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

def test_imports():
    """Test 1: Can import all required modules"""
    print("\n[TEST 1] Import Test")
    print("=" * 60)
    try:
        from gui.controllers import GUIController
        from gui.constants import ACTION_EMOJIS
        import pandas as pd
        import yaml
        print("[PASS] All modules imported successfully")
        print("   - GUIController")
        print("   - pandas")
        print("   - yaml")
        print("   - gui.constants")
        return True
    except Exception as e:
        print(f"[FAIL] Import failed: {e}")
        return False

def test_schema_file():
    """Test 2: Schema file exists and is valid"""
    print("\n[TEST 2] Schema File Test")
    print("=" * 60)
    try:
        from pathlib import Path
        import yaml

        schema_path = Path("config/required_columns.yml")
        if not schema_path.exists():
            print(f"[FAIL] Schema file not found: {schema_path}")
            return False

        with open(schema_path, 'r', encoding='utf-8') as f:
            schema = yaml.safe_load(f)

        required_keys = ['required_columns', 'column_types', 'validation_rules']
        for key in required_keys:
            if key not in schema:
                print(f"[FAIL] Missing key in schema: {key}")
                return False

        print("[PASS] Schema file is valid")
        print(f"   - Required columns: {schema['required_columns']}")
        print(f"   - Validation rules: {len(schema['validation_rules'])} rules")
        return True

    except Exception as e:
        print(f"[FAIL] Schema file error: {e}")
        return False

def test_sample_file():
    """Test 3: Sample file exists and is readable"""
    print("\n[TEST 3] Sample File Test")
    print("=" * 60)
    try:
        import pandas as pd
        from pathlib import Path

        sample_path = Path("01_input/sample_tasks.csv")
        if not sample_path.exists():
            print(f"[FAIL] Sample file not found: {sample_path}")
            return False

        df = pd.read_csv(sample_path, encoding='utf-8-sig')

        print("[PASS] Sample file loaded successfully")
        print(f"   - Rows: {len(df)}")
        print(f"   - Columns: {list(df.columns)}")
        print(f"   - First task: {df.iloc[0]['comment'][:30]}...")
        return True

    except Exception as e:
        print(f"[FAIL] Sample file error: {e}")
        return False

def test_load_task_file():
    """Test 4: Controller.load_task_file() works with real file"""
    print("\n[TEST 4] Load Task File Test")
    print("=" * 60)
    try:
        from gui.controllers import GUIController
        from pathlib import Path
        import tkinter as tk

        # Initialize minimal controller with mock main_window
        class MockMainWindow:
            def __init__(self):
                self.root = tk.Tk()
                self.root.withdraw()  # Hide window
                self.toast = None

        main_window = MockMainWindow()
        controller = GUIController(main_window)

        # Load sample file
        file_path = str(Path("01_input/sample_tasks.csv").absolute())
        result = controller.load_task_file(file_path)

        if not result['success']:
            print(f"[FAIL] Loading failed: {result.get('error', 'Unknown error')}")
            return False

        tasks = result['tasks']
        if len(tasks) == 0:
            print("[FAIL] No tasks loaded")
            return False

        print("[PASS] Tasks loaded successfully")
        print(f"   - Total tasks: {len(tasks)}")
        print(f"   - File format: {result['file_format']}")
        print(f"   - First task:")
        print(f"      * Video ID: {tasks[0]['videoId']}")
        print(f"      * Account: {tasks[0]['accountId']}")
        print(f"      * Comment: {tasks[0]['comment'][:40]}...")
        print(f"      * Mode: {tasks[0]['replyMode']}")
        return True

    except Exception as e:
        print(f"[FAIL] Load task file error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_validate_tasks():
    """Test 5: Controller.validate_tasks() validates correctly"""
    print("\n[TEST 5] Validate Tasks Test")
    print("=" * 60)
    try:
        from gui.controllers import GUIController
        from pathlib import Path
        import tkinter as tk

        # Initialize minimal controller with mock main_window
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

        if not result['success']:
            print(f"[FAIL] Validation process failed: {result.get('errors', ['Unknown'])}")
            return False

        print("[PASS] Validation completed")
        print(f"   - Is valid: {result['is_valid']}")
        print(f"   - Total tasks: {result['total_tasks']}")
        print(f"   - Errors: {len(result['errors'])} errors")
        print(f"   - Warnings: {len(result['warnings'])} warnings")

        if result['errors']:
            print("\n   Errors found:")
            for error in result['errors'][:3]:  # Show first 3
                print(f"      - {error}")

        if result['warnings']:
            print("\n   Warnings found:")
            for warning in result['warnings'][:3]:
                print(f"      - {warning}")

        return True

    except Exception as e:
        print(f"[FAIL] Validate tasks error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_video_id_extraction():
    """Test 6: YouTube video ID extraction"""
    print("\n[TEST 6] Video ID Extraction Test")
    print("=" * 60)
    try:
        from gui.controllers import GUIController
        import tkinter as tk

        # Initialize minimal controller with mock main_window
        class MockMainWindow:
            def __init__(self):
                self.root = tk.Tk()
                self.root.withdraw()
                self.toast = None

        main_window = MockMainWindow()
        controller = GUIController(main_window)

        # Test URL formats
        test_cases = [
            ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://www.youtube.com/watch?v=jNQXAC9IVRw", "jNQXAC9IVRw"),
            ("https://youtu.be/9bZkp7q19f0", "9bZkp7q19f0"),
        ]

        all_passed = True
        for url, expected_id in test_cases:
            video_id = controller._extract_video_id(url)
            if video_id == expected_id:
                print(f"[PASS] {url[:40]}... -> {video_id}")
            else:
                print(f"[FAIL] {url[:40]}... -> Expected: {expected_id}, Got: {video_id}")
                all_passed = False

        return all_passed

    except Exception as e:
        print(f"[FAIL] Video ID extraction error: {e}")
        return False

def run_all_tests():
    """Run all Phase 2 tests"""
    print("\n" + "=" * 60)
    print("PHASE 2 INTEGRATION TEST - Task File Loading & Validation")
    print("=" * 60)

    tests = [
        ("Import Test", test_imports),
        ("Schema File Test", test_schema_file),
        ("Sample File Test", test_sample_file),
        ("Load Task File", test_load_task_file),
        ("Validate Tasks", test_validate_tasks),
        ("Video ID Extraction", test_video_id_extraction),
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
        print("\n[SUCCESS] All Phase 2 tests passed!")
        print("Ready for: GUI testing with real files")
    else:
        print(f"\n[WARNING] {total_count - passed_count} test(s) failed")
        print("Review errors above before proceeding")

    return passed_count == total_count

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
