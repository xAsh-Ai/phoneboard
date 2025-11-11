"""
YouTube Login GUI Integration Test (Simple Version)
Unicode-free version for Windows cp949 encoding
"""

import sys
from pathlib import Path
import json

sys.path.insert(0, str(Path(__file__).parent))

from gui.controllers import GUIController
from src.youtube.natural_google_login import GoogleAccount


def test_config_file():
    """Test 1: Configuration file check"""
    print("\n" + "=" * 60)
    print("Test 1: Google Accounts Configuration File")
    print("=" * 60)

    config_path = Path("config/google_accounts.json")

    if not config_path.exists():
        print("[FAIL] config/google_accounts.json not found")
        return False

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        print("[PASS] Configuration file loaded")
        print(f"  - Schema: {data.get('$schema', 'N/A')}")
        print(f"  - Version: {data.get('version', 'N/A')}")
        print(f"  - Accounts: {len(data.get('accounts', []))}")

        for account in data.get('accounts', []):
            print(f"\n  Account: {account.get('id')}")
            print(f"    Email: {account.get('email')}")
            print(f"    Device: {account.get('assigned_device', 'None')}")
            print(f"    Status: {account.get('login_status', 'unknown')}")

        return True

    except Exception as e:
        print(f"[FAIL] Error loading config: {e}")
        return False


def test_controller():
    """Test 2: Controller methods"""
    print("\n" + "=" * 60)
    print("Test 2: Controller Methods")
    print("=" * 60)

    try:
        class MockLogsPanel:
            def add_log(self, level, message, device_id=None):
                pass  # Silently ignore log calls in test

        class MockWindow:
            def __init__(self):
                self.logs_panel = MockLogsPanel()

        controller = GUIController(MockWindow())
        print("[PASS] Controller initialized")

        accounts = controller.load_google_accounts()
        print(f"[PASS] Loaded {len(accounts)} accounts")

        if accounts and accounts[0].get('assigned_device'):
            status = controller.get_login_status(accounts[0]['assigned_device'])
            print(f"[PASS] Got login status: {status.get('status')}")

        screenshots = controller.get_login_screenshots("test_device")
        print(f"[PASS] Got {len(screenshots)} screenshots")

        return True

    except Exception as e:
        print(f"[FAIL] Controller test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_imports():
    """Test 3: Import structure"""
    print("\n" + "=" * 60)
    print("Test 3: Import Structure")
    print("=" * 60)

    try:
        from gui.youtube_login_panel import YouTubeLoginPanel
        print("[PASS] YouTubeLoginPanel imported")

        from src.youtube.natural_google_login import NaturalGoogleLogin
        print("[PASS] NaturalGoogleLogin imported")

        test_account = GoogleAccount(email="test@gmail.com", password="test")
        print(f"[PASS] GoogleAccount created: {test_account.email}")

        return True

    except Exception as e:
        print(f"[FAIL] Import test failed: {e}")
        return False


def test_panel():
    """Test 4: Panel initialization"""
    print("\n" + "=" * 60)
    print("Test 4: YouTube Login Panel")
    print("=" * 60)

    try:
        import tkinter as tk
        from tkinter import ttk
        from gui.youtube_login_panel import YouTubeLoginPanel

        class MockController:
            def load_google_accounts(self):
                return []

        class MockWindow:
            def __init__(self):
                self.logs_panel = None

        root = tk.Tk()
        root.withdraw()

        notebook = ttk.Notebook(root)
        controller = MockController()
        controller.main_window = MockWindow()

        panel = YouTubeLoginPanel(notebook, controller)
        print("[PASS] YouTubeLoginPanel initialized")

        root.destroy()
        return True

    except Exception as e:
        print(f"[FAIL] Panel test failed: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("YouTube Login GUI Integration Test")
    print("=" * 60)

    results = []
    results.append(("Config File", test_config_file()))
    results.append(("Controller", test_controller()))
    results.append(("Imports", test_imports()))
    results.append(("Panel", test_panel()))

    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    passed = sum(1 for _, r in results if r)
    total = len(results)

    for name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{status} {name}")

    print(f"\nResults: {passed}/{total} tests passed")
    print("=" * 60)

    if passed == total:
        print("\nAll tests passed! Ready for integration.")
        print("\nNext steps:")
        print("1. Run: python run_gui.py")
        print("2. Open YouTube Login tab")
        print("3. Add Google account")
        print("4. Assign to device")
        print("5. Start login")
    else:
        print("\nSome tests failed. Review errors above.")

    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
