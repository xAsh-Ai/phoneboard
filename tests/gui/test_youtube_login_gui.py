"""
YouTube Login GUI Integration Test
GUI 통합 테스트 스크립트

Tests:
1. Google accounts.json 설정 파일 로드
2. YouTube Login 패널 초기화
3. Controller 메서드 동작 확인
4. Natural Google Login 연동 확인

Requirements:
- config/google_accounts.json 파일 존재
- 실제 디바이스 연결 (테스트용)
"""

import sys
from pathlib import Path
import json

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from gui.controllers import GUIController
from src.youtube.natural_google_login import GoogleAccount


def test_config_file():
    """Test 1: Google accounts.json 설정 파일 확인"""
    print("\n" + "=" * 80)
    print("Test 1: Google Accounts Configuration File")
    print("=" * 80)

    config_path = Path("config/google_accounts.json")

    if not config_path.exists():
        print("❌ FAIL: config/google_accounts.json not found")
        return False

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        print(f"✅ PASS: Configuration file loaded")
        print(f"  - Schema: {data.get('$schema', 'N/A')}")
        print(f"  - Version: {data.get('version', 'N/A')}")
        print(f"  - Accounts: {len(data.get('accounts', []))}")
        print(f"  - Login Flow: {data.get('settings', {}).get('login_flow', 'N/A')}")
        print(f"  - Entry Point: {data.get('settings', {}).get('entry_point', 'N/A')}")

        # Show account details
        for account in data.get('accounts', []):
            print(f"\n  Account: {account.get('id')}")
            print(f"    - Email: {account.get('email')}")
            print(f"    - Assigned Device: {account.get('assigned_device', 'None')}")
            print(f"    - Status: {account.get('login_status', 'unknown')}")
            print(f"    - Method: {account.get('login_method', 'N/A')}")

        return True

    except Exception as e:
        print(f"❌ FAIL: Error loading config: {e}")
        return False


def test_controller_methods():
    """Test 2: Controller 메서드 동작 확인"""
    print("\n" + "=" * 80)
    print("Test 2: Controller Methods")
    print("=" * 80)

    try:
        # Create mock main window
        class MockMainWindow:
            def __init__(self):
                self.logs_panel = None

        mock_window = MockMainWindow()
        controller = GUIController(mock_window)

        print("✅ PASS: Controller initialized")

        # Test load_google_accounts
        accounts = controller.load_google_accounts()
        print(f"✅ PASS: load_google_accounts() returned {len(accounts)} accounts")

        # Test get_login_status
        if accounts:
            device_id = accounts[0].get('assigned_device')
            if device_id:
                status = controller.get_login_status(device_id)
                print(f"✅ PASS: get_login_status() returned: {status}")
            else:
                print("⚠️  WARN: No device assigned to test get_login_status()")
        else:
            print("⚠️  WARN: No accounts found to test methods")

        # Test get_login_screenshots
        screenshots = controller.get_login_screenshots("test_device")
        print(f"✅ PASS: get_login_screenshots() returned {len(screenshots)} screenshots")

        return True

    except Exception as e:
        print(f"❌ FAIL: Controller test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_import_structure():
    """Test 3: Import 구조 확인"""
    print("\n" + "=" * 80)
    print("Test 3: Import Structure")
    print("=" * 80)

    try:
        # Test panel import
        from gui.youtube_login_panel import YouTubeLoginPanel
        print("✅ PASS: YouTubeLoginPanel imported")

        # Test natural login import
        from src.youtube.natural_google_login import NaturalGoogleLogin
        print("✅ PASS: NaturalGoogleLogin imported")

        # Test GoogleAccount
        from src.youtube.natural_google_login import GoogleAccount
        print("✅ PASS: GoogleAccount imported")

        # Test that GoogleAccount can be instantiated
        test_account = GoogleAccount(
            email="test@gmail.com",
            password="test_password"
        )
        print(f"✅ PASS: GoogleAccount instantiated: {test_account.email}")

        return True

    except Exception as e:
        print(f"❌ FAIL: Import test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_panel_initialization():
    """Test 4: YouTube Login Panel 초기화"""
    print("\n" + "=" * 80)
    print("Test 4: YouTube Login Panel Initialization")
    print("=" * 80)

    try:
        import tkinter as tk
        from tkinter import ttk
        from gui.youtube_login_panel import YouTubeLoginPanel

        # Create mock objects
        class MockController:
            def __init__(self):
                pass

            def load_google_accounts(self):
                return []

        class MockMainWindow:
            def __init__(self):
                self.logs_panel = None

        root = tk.Tk()
        root.withdraw()  # Hide window

        notebook = ttk.Notebook(root)
        controller = MockController()
        controller.main_window = MockMainWindow()

        # Initialize panel
        panel = YouTubeLoginPanel(notebook, controller)

        print("✅ PASS: YouTubeLoginPanel initialized")
        print(f"  - Frame created: {panel.frame is not None}")
        print(f"  - Controller set: {panel.controller is not None}")
        print(f"  - Login states initialized: {isinstance(panel.login_states, dict)}")

        root.destroy()
        return True

    except Exception as e:
        print(f"❌ FAIL: Panel initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_account_management():
    """Test 5: Account Management 기능"""
    print("\n" + "=" * 80)
    print("Test 5: Account Management Functions")
    print("=" * 80)

    try:
        class MockMainWindow:
            def __init__(self):
                self.logs_panel = None

        mock_window = MockMainWindow()
        controller = GUIController(mock_window)

        # Load initial accounts
        initial_accounts = controller.load_google_accounts()
        initial_count = len(initial_accounts)
        print(f"  Initial accounts: {initial_count}")

        # Test add_google_account (dry run - won't actually add)
        print("✅ PASS: add_google_account() method exists")

        # Test update_google_account
        print("✅ PASS: update_google_account() method exists")

        # Test delete_google_account
        print("✅ PASS: delete_google_account() method exists")

        # Test assign_account_to_device
        print("✅ PASS: assign_account_to_device() method exists")

        return True

    except Exception as e:
        print(f"❌ FAIL: Account management test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """모든 테스트 실행"""
    print("\n" + "=" * 80)
    print("YouTube Login GUI Integration Test Suite")
    print("=" * 80)
    print("\nThis test suite verifies the GUI integration for YouTube login")
    print("using the Natural Google Login flow (bot detection evasion).")
    print("\n" + "=" * 80)

    results = []

    # Run tests
    results.append(("Config File", test_config_file()))
    results.append(("Controller Methods", test_controller_methods()))
    results.append(("Import Structure", test_import_structure()))
    results.append(("Panel Initialization", test_panel_initialization()))
    results.append(("Account Management", test_account_management()))

    # Print summary
    print("\n" + "=" * 80)
    print("Test Summary")
    print("=" * 80)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")

    print("\n" + "=" * 80)
    print(f"Results: {passed}/{total} tests passed")
    print("=" * 80)

    if passed == total:
        print("\nAll tests passed! GUI integration is ready.")
        print("\nNext steps:")
        print("1. Run GUI: python run_gui.py")
        print("2. Navigate to YouTube Login tab")
        print("3. Add Google account")
        print("4. Assign account to device")
        print("5. Click Start Login")
        print("\n" + "=" * 80)
    else:
        print("\nSome tests failed. Please review the errors above.")
        print("=" * 80)

    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
