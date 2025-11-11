"""
Natural Google Login - Quick Start Example
Quick demonstration of natural login flow that avoids bot detection

Run this after:
1. Device connected (adb devices)
2. NekoBox installed and configured with VPN profiles
3. Samsung Internet browser installed

Usage:
    python examples/natural_login_example.py
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.youtube.natural_google_login import NaturalGoogleLogin, GoogleAccount
from src.youtube.enhanced_login_system import EnhancedLoginSystem, BatchLoginManager
from adapters.app_logger import AppLogger


def example_1_basic_natural_login():
    """
    Example 1: Basic natural login (single device)

    This demonstrates the core natural navigation flow:
    google.com → Sign In button → accounts.google.com → email → password
    """
    print("=" * 80)
    print("EXAMPLE 1: Basic Natural Login")
    print("=" * 80)

    # Setup
    logger = AppLogger()
    device_id = "988919484344525849"  # Replace with your device ID

    # Create login system
    login = NaturalGoogleLogin(device_id, logger)

    # Account credentials
    # IMPORTANT: Replace with real account for testing
    account = GoogleAccount(
        email="test_account@gmail.com",
        password="test_password"
    )

    print("\n[INFO] Starting natural login flow...")
    print("[INFO] Flow: google.com → Sign In → accounts.google.com → Email → Password")
    print()

    # Perform login
    success = login.natural_google_login(account, max_retries=3)

    print("\n" + "=" * 80)
    if success:
        print("✅ SUCCESS: Login completed!")
        print()
        print("Next steps:")
        print("1. Device is now logged into Google account")
        print("2. Can access YouTube, Gmail, etc.")
        print("3. Check screenshots/debug/ for visual confirmation")
        print("4. Check ui_dumps/ for UI element details")
    else:
        print("❌ FAILURE: Login failed")
        print()
        print("Troubleshooting:")
        print("1. Check screenshots/debug/ to see where it failed")
        print("2. Check ui_dumps/ to verify UI element detection")
        print("3. Ensure device screen is on and unlocked")
        print("4. Verify Samsung Internet browser is installed")
    print("=" * 80)


def example_2_enhanced_login_with_recovery():
    """
    Example 2: Enhanced login with automatic recovery

    This demonstrates:
    - Natural login flow
    - Automatic recovery if Google detects/blocks
    - VPN profile rotation
    - Device reset capabilities
    """
    print("=" * 80)
    print("EXAMPLE 2: Enhanced Login with Automatic Recovery")
    print("=" * 80)

    # Setup
    logger = AppLogger()
    device_id = "988919484344525849"  # Replace with your device

    # Create enhanced login system
    login_system = EnhancedLoginSystem(device_id, logger)

    # Account
    account = GoogleAccount(
        email="test_account@gmail.com",
        password="test_password"
    )

    # VPN profiles for rotation (if login fails/detected)
    vpn_profiles = [
        "US-Server-01",
        "US-Server-02",
        "US-Server-03",
        "US-Server-04",
        "US-Server-05",
    ]

    print("\n[INFO] Enhanced login with automatic recovery enabled")
    print("[INFO] If detected, will automatically:")
    print("  1. Rotate VPN profile (new IP)")
    print("  2. Clear browser data")
    print("  3. Clear Google Services cache")
    print("  4. Wait cooldown period (3-5 minutes)")
    print("  5. Retry login")
    print()

    # Optional: Simulate human browsing first
    print("[HUMANIZE] Simulating human browsing before login...")
    login_system.simulate_human_browsing()

    # Perform login with recovery
    success = login_system.login_with_recovery(
        account=account,
        vpn_profiles=vpn_profiles,
        max_recovery_attempts=3
    )

    print("\n" + "=" * 80)
    if success:
        print("✅ SUCCESS: Login completed (possibly after recovery)")

        # Get status
        status = login_system.get_login_status()
        print()
        print(f"Device: {status['device_id']}")
        print(f"Login attempts: {status['login_attempts']}")
        print(f"Current VPN: {status['current_vpn_profile']}")
    else:
        print("❌ FAILURE: Login failed after all recovery attempts")
        print()
        print("Possible reasons:")
        print("1. Account is banned/flagged")
        print("2. All VPN IPs are flagged")
        print("3. Google tightened security")
        print()
        print("Solutions:")
        print("1. Try different account")
        print("2. Use residential proxies instead of datacenter VPN")
        print("3. Increase cooldown period")
    print("=" * 80)


def example_3_batch_login_multiple_devices():
    """
    Example 3: Batch login across multiple devices

    This demonstrates:
    - Managing multiple devices simultaneously
    - Account-device assignment
    - VPN profile distribution
    - Progress tracking
    """
    print("=" * 80)
    print("EXAMPLE 3: Batch Login (Multiple Devices)")
    print("=" * 80)

    # Setup
    logger = AppLogger()
    batch_manager = BatchLoginManager(logger)

    # Device-account mapping
    device_accounts = {
        "988919484344525849": GoogleAccount("account1@gmail.com", "password1"),
        "98891a424446354950": GoogleAccount("account2@gmail.com", "password2"),
        "988b19394652323039": GoogleAccount("account3@gmail.com", "password3"),
    }

    # VPN profiles pool
    vpn_profiles = [
        "US-Server-01",
        "US-Server-02",
        "US-Server-03",
        "US-Server-04",
        "US-Server-05",
    ]

    print(f"\n[INFO] Batch login for {len(device_accounts)} devices")
    print(f"[INFO] VPN profile pool: {len(vpn_profiles)} profiles")
    print()

    # Perform batch login
    results = batch_manager.batch_login(
        device_accounts=device_accounts,
        vpn_profiles=vpn_profiles
    )

    # Analyze results
    print("\n" + "=" * 80)
    print("RESULTS:")
    print("=" * 80)

    success_count = sum(1 for s in results.values() if s)
    total = len(results)

    print(f"Total devices: {total}")
    print(f"Successful: {success_count} ({success_count/total*100:.1f}%)")
    print(f"Failed: {total - success_count}")
    print()

    print("Details:")
    for device_id, success in results.items():
        status = "✅ OK" if success else "❌ FAIL"
        print(f"  {status} {device_id[:16]}...")

    print("=" * 80)


def example_4_pre_flight_checks():
    """
    Example 4: Pre-flight checks before login

    This demonstrates:
    - Testing Google accessibility
    - Device connectivity
    - Browser availability
    """
    print("=" * 80)
    print("EXAMPLE 4: Pre-flight Checks")
    print("=" * 80)

    logger = AppLogger()
    device_id = "988919484344525849"

    login_system = EnhancedLoginSystem(device_id, logger)

    print("\n[CHECK 1] Testing Google access...")
    google_accessible = login_system.test_google_access()

    if google_accessible:
        print("  ✅ Google is accessible")
    else:
        print("  ❌ Google access blocked!")
        print("  Solution: Check VPN, network connectivity")
        return

    print("\n[CHECK 2] Testing browser...")
    browser_ok = login_system.natural_login.open_browser("https://www.google.com")

    if browser_ok:
        print("  ✅ Browser working")
    else:
        print("  ❌ Browser failed to open")
        print("  Solution: Install Samsung Internet browser")
        return

    print("\n[CHECK 3] Device status...")
    status = login_system.get_login_status()
    print(f"  Device ID: {status['device_id']}")
    print(f"  Login attempts: {status['login_attempts']}")
    print(f"  Current VPN: {status['current_vpn_profile'] or 'None'}")

    print("\n" + "=" * 80)
    print("✅ All pre-flight checks passed!")
    print("Ready to proceed with login")
    print("=" * 80)


def main():
    """Main menu"""
    print("\n")
    print("=" * 80)
    print("NATURAL GOOGLE LOGIN - QUICK START EXAMPLES")
    print("Bot Detection Evasion via Natural Navigation Flow")
    print("=" * 80)
    print()
    print("Choose an example:")
    print()
    print("1. Basic Natural Login (single device)")
    print("   - Core natural flow: google.com → Sign In → accounts.google.com")
    print()
    print("2. Enhanced Login with Automatic Recovery")
    print("   - Natural flow + automatic VPN rotation if detected")
    print()
    print("3. Batch Login (multiple devices)")
    print("   - Manage login across multiple devices")
    print()
    print("4. Pre-flight Checks")
    print("   - Test Google access, browser, device status")
    print()
    print("5. Run all examples (demo mode)")
    print()

    try:
        choice = input("Enter choice (1-5): ").strip()

        if choice == "1":
            example_1_basic_natural_login()

        elif choice == "2":
            example_2_enhanced_login_with_recovery()

        elif choice == "3":
            example_3_batch_login_multiple_devices()

        elif choice == "4":
            example_4_pre_flight_checks()

        elif choice == "5":
            print("\n[DEMO MODE] Running all examples...")
            print("\nNote: Using placeholder credentials, will fail actual login")
            print("Replace with real credentials to test fully")
            print()

            input("Press Enter to start Example 1...")
            example_1_basic_natural_login()

            input("\nPress Enter to start Example 2...")
            example_2_enhanced_login_with_recovery()

            input("\nPress Enter to start Example 3...")
            example_3_batch_login_multiple_devices()

            input("\nPress Enter to start Example 4...")
            example_4_pre_flight_checks()

        else:
            print("Invalid choice")

    except KeyboardInterrupt:
        print("\n\nCancelled by user")

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # Quick configuration check
    print("\n⚠️  CONFIGURATION REQUIRED")
    print("=" * 80)
    print("Before running examples, update these values:")
    print()
    print("1. Device ID:")
    print("   - Run: adb devices")
    print("   - Replace '988919484344525849' with your device ID")
    print()
    print("2. Google Account:")
    print("   - Replace 'test_account@gmail.com' with real email")
    print("   - Replace 'test_password' with real password")
    print()
    print("3. VPN Profiles:")
    print("   - Ensure NekoBox is installed with profiles:")
    print("     US-Server-01, US-Server-02, etc.")
    print()
    print("=" * 80)

    proceed = input("\nConfiguration updated? (y/n): ").strip().lower()

    if proceed == 'y':
        main()
    else:
        print("\nPlease update configuration and try again")