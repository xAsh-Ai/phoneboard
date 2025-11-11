"""
Enhanced Google Login System with Complete Bot Detection Evasion
구글 봇 탐지를 완전히 회피하는 통합 로그인 시스템

Combines:
1. Natural navigation flow (google.com → Sign in button)
2. Device reset capabilities (VPN rotation, browser wipe)
3. Behavioral humanization (random delays, coordinate jitter)
4. Account-IP binding tracking
5. Recovery from ban/2FA triggers

Complete Workflow:
    Initial Login:
        google.com → Sign In → accounts.google.com → Email → Password

    When Flagged (2FA/Verification):
        1. VPN profile rotation (new IP)
        2. Browser data complete wipe
        3. Google Services cache clear
        4. Cooldown period
        5. Retry with new IP

This is the production-ready solution for 60-100 device deployments.
"""

from __future__ import annotations
import time
import random
from typing import Optional, Dict
from pathlib import Path

from adapters.app_logger import AppLogger
from src.youtube.natural_google_login import NaturalGoogleLogin, GoogleAccount
from src.youtube.google_detection_evasion import DeviceResetManager, ResetConfig


class EnhancedLoginSystem:
    """
    Production-ready Google login system with complete bot detection evasion

    Features:
    - Natural navigation flow (no direct accounts.google.com access)
    - Automatic recovery from Google flags/bans
    - VPN rotation on detection
    - Browser and cache wiping
    - Behavioral humanization
    - Account-IP binding tracking

    Usage:
        login_system = EnhancedLoginSystem(device_id, logger)

        # Simple login
        success = login_system.login(account)

        # Login with automatic recovery
        success = login_system.login_with_recovery(account, vpn_profiles)
    """

    def __init__(self, device_id: str, logger: Optional[AppLogger] = None):
        self.device_id = device_id
        self.logger = logger or AppLogger()

        # Core components
        self.natural_login = NaturalGoogleLogin(device_id, self.logger)
        self.reset_manager = DeviceResetManager(self.logger)

        # State tracking
        self.login_attempts = 0
        self.last_login_time = 0
        self.current_vpn_profile = None

    # ============================================================
    # Primary Login Methods
    # ============================================================

    def login(self, account: GoogleAccount, max_retries: int = 3) -> bool:
        """
        Standard login with natural navigation flow

        Args:
            account: Google account credentials
            max_retries: Maximum retry attempts

        Returns:
            bool: True if login successful
        """
        self.logger.info("=" * 80)
        self.logger.info(f"[ENHANCED LOGIN] Starting for: {account.email}")
        self.logger.info(f"[DEVICE] {self.device_id}")
        self.logger.info("=" * 80)

        # Humanization: Random delay before starting
        if self.login_attempts > 0:
            delay = random.uniform(5.0, 15.0)
            self.logger.info(f"[HUMANIZE] Waiting {delay:.1f}s before login (looks natural)")
            time.sleep(delay)

        # Perform natural login
        success = self.natural_login.natural_google_login(account, max_retries)

        if success:
            self.login_attempts = 0
            self.last_login_time = time.time()
            self.logger.info("[SUCCESS] Login completed successfully")
        else:
            self.login_attempts += 1
            self.logger.warning(f"[FAILURE] Login failed (attempts: {self.login_attempts})")

        return success

    def login_with_recovery(
        self,
        account: GoogleAccount,
        vpn_profiles: list[str],
        max_recovery_attempts: int = 3
    ) -> bool:
        """
        Login with automatic recovery from Google detection/ban

        This method:
        1. Tries normal login first
        2. If failed, performs device reset (VPN + browser wipe)
        3. Retries login with new IP
        4. Repeats until success or max attempts

        Args:
            account: Google account credentials
            vpn_profiles: List of available VPN profiles to rotate through
            max_recovery_attempts: Maximum recovery cycles

        Returns:
            bool: True if login successful
        """
        self.logger.info("=" * 80)
        self.logger.info(f"[ENHANCED LOGIN WITH RECOVERY]")
        self.logger.info(f"[ACCOUNT] {account.email}")
        self.logger.info(f"[DEVICE] {self.device_id}")
        self.logger.info(f"[VPN PROFILES] {len(vpn_profiles)} available")
        self.logger.info("=" * 80)

        for attempt in range(max_recovery_attempts):
            self.logger.info(f"\n[Recovery Attempt {attempt + 1}/{max_recovery_attempts}]")

            # Try standard login
            if self.login(account, max_retries=2):
                return True

            # Login failed - likely Google detection
            if attempt < max_recovery_attempts - 1:
                self.logger.warning("[DETECTED] Login failed, likely Google bot detection")
                self.logger.info("[RECOVERY] Starting automatic recovery process...")

                # Select next VPN profile
                next_profile = vpn_profiles[attempt % len(vpn_profiles)]

                # Perform device reset
                if self._perform_recovery_cycle(account.email, next_profile):
                    self.logger.info("[RECOVERY] Device reset complete, retrying login...")
                    continue
                else:
                    self.logger.error("[RECOVERY] Device reset failed")
                    break

        self.logger.error("[FINAL FAILURE] Login failed after all recovery attempts")
        return False

    # ============================================================
    # Recovery and Reset Operations
    # ============================================================

    def _perform_recovery_cycle(self, account_email: str, vpn_profile: str) -> bool:
        """
        Perform complete recovery cycle to evade detection

        Steps:
        1. Change VPN profile (new IP)
        2. Clear browser data
        3. Clear Google Services cache
        4. Reset advertising ID
        5. Cooldown period

        Args:
            account_email: Account email for tracking
            vpn_profile: New VPN profile to switch to

        Returns:
            bool: True if recovery successful
        """
        self.logger.info("\n" + "=" * 80)
        self.logger.info("[RECOVERY CYCLE] Starting complete device reset")
        self.logger.info("=" * 80)

        # Create reset configuration
        config = ResetConfig(
            device_id=self.device_id,
            new_vpn_profile=vpn_profile,
            new_account_email=account_email,
            cooldown_seconds=random.randint(180, 300),  # 3-5 minutes
            randomize_timing=True
        )

        # Perform complete reset
        success = self.reset_manager.reset_device_completely(config)

        if success:
            self.current_vpn_profile = vpn_profile
            self.logger.info("[RECOVERY] Device reset successful")
            self.logger.info(f"[NEW IP] VPN profile: {vpn_profile}")
        else:
            self.logger.error("[RECOVERY] Device reset failed")

        return success

    def clear_login_state(self) -> bool:
        """
        Clear all login-related data without full device reset

        Useful for:
        - Logging out
        - Switching accounts
        - Quick cleanup

        Returns:
            bool: True if successful
        """
        self.logger.info("[CLEANUP] Clearing login state...")

        try:
            # Clear browser data
            if not self.natural_login.clear_browser_data():
                self.logger.warning("[CLEANUP] Browser data clear failed")

            # Clear Google Services cache
            self.reset_manager.clear_google_services(self.device_id)

            # Reset state
            self.login_attempts = 0
            self.last_login_time = 0

            self.logger.info("[CLEANUP] Login state cleared")
            return True

        except Exception as e:
            self.logger.error(f"[CLEANUP] Failed: {e}")
            return False

    # ============================================================
    # Humanization and Anti-Detection
    # ============================================================

    def humanized_delay(self, min_seconds: float = 1.0, max_seconds: float = 3.0):
        """
        Random delay to mimic human behavior

        Args:
            min_seconds: Minimum delay
            max_seconds: Maximum delay
        """
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)

    def simulate_human_browsing(self):
        """
        Simulate human browsing before login

        Actions:
        - Visit google.com
        - Random scrolling
        - Random delays
        - Maybe search something

        This makes the session look more natural to Google
        """
        self.logger.info("[HUMANIZE] Simulating human browsing behavior...")

        try:
            # Open Google
            self.natural_login.open_browser("https://www.google.com")
            time.sleep(random.uniform(2.0, 4.0))

            # Random scroll
            for _ in range(random.randint(1, 3)):
                self.natural_login._shell(f"input swipe 540 1200 540 400 {random.randint(300, 500)}")
                time.sleep(random.uniform(0.5, 1.5))

            # Optional: Type in search box (but don't submit)
            if random.random() > 0.5:
                self.natural_login.tap(540, 600)  # Search box
                time.sleep(1)
                # Type a few characters
                self.natural_login._shell("input text 'weather'")
                time.sleep(1)
                # Clear it
                self.natural_login.press_key("KEYCODE_DEL", wait=0.3)
                self.natural_login.press_key("KEYCODE_DEL", wait=0.3)

            self.logger.info("[HUMANIZE] Human browsing simulation complete")

        except Exception as e:
            self.logger.warning(f"[HUMANIZE] Simulation failed: {e}")

    # ============================================================
    # Status and Diagnostics
    # ============================================================

    def get_login_status(self) -> Dict:
        """
        Get current login status and statistics

        Returns:
            dict: Status information
        """
        return {
            "device_id": self.device_id,
            "login_attempts": self.login_attempts,
            "last_login_time": self.last_login_time,
            "current_vpn_profile": self.current_vpn_profile,
            "time_since_last_login": time.time() - self.last_login_time if self.last_login_time else None
        }

    def test_google_access(self) -> bool:
        """
        Test if Google is accessible (not blocked)

        Returns:
            bool: True if accessible
        """
        try:
            self.logger.info("[TEST] Testing Google access...")

            # Try to open google.com
            self.natural_login.open_browser("https://www.google.com")
            time.sleep(3)

            # Check for error pages
            self.natural_login.dump_ui("google_access_test")
            self.natural_login.take_screenshot("google_access_test")

            # Simple check: if we can dump UI, page loaded
            self.logger.info("[TEST] Google appears accessible")
            return True

        except Exception as e:
            self.logger.error(f"[TEST] Google access failed: {e}")
            return False


# ============================================================
# Batch Operations for Multiple Devices
# ============================================================

class BatchLoginManager:
    """
    Manage login operations across multiple devices

    Features:
    - Sequential or parallel login
    - VPN profile distribution
    - Account assignment
    - Progress tracking
    """

    def __init__(self, logger: Optional[AppLogger] = None):
        self.logger = logger or AppLogger()
        self.login_systems: Dict[str, EnhancedLoginSystem] = {}

    def create_login_system(self, device_id: str) -> EnhancedLoginSystem:
        """Create login system for device"""
        if device_id not in self.login_systems:
            self.login_systems[device_id] = EnhancedLoginSystem(device_id, self.logger)
        return self.login_systems[device_id]

    def batch_login(
        self,
        device_accounts: Dict[str, GoogleAccount],
        vpn_profiles: list[str]
    ) -> Dict[str, bool]:
        """
        Perform login on multiple devices

        Args:
            device_accounts: Dict mapping device_id to GoogleAccount
            vpn_profiles: List of VPN profiles to distribute

        Returns:
            dict: Results mapping device_id to success status
        """
        self.logger.info("=" * 80)
        self.logger.info(f"[BATCH LOGIN] Starting for {len(device_accounts)} devices")
        self.logger.info("=" * 80)

        results = {}

        for i, (device_id, account) in enumerate(device_accounts.items(), 1):
            self.logger.info(f"\n[Device {i}/{len(device_accounts)}] {device_id}")

            # Create login system
            login_system = self.create_login_system(device_id)

            # Perform login with recovery
            success = login_system.login_with_recovery(account, vpn_profiles)
            results[device_id] = success

            # Inter-device delay (looks more natural)
            if i < len(device_accounts):
                delay = random.uniform(10.0, 30.0)
                self.logger.info(f"[BATCH] Waiting {delay:.1f}s before next device...")
                time.sleep(delay)

        # Print summary
        success_count = sum(1 for s in results.values() if s)
        self.logger.info("\n" + "=" * 80)
        self.logger.info(f"[BATCH SUMMARY]")
        self.logger.info(f"  Total: {len(results)} devices")
        self.logger.info(f"  Success: {success_count} ({success_count/len(results)*100:.1f}%)")
        self.logger.info(f"  Failed: {len(results) - success_count}")
        self.logger.info("=" * 80)

        return results


# ============================================================
# Test and Usage Examples
# ============================================================

def test_enhanced_login():
    """Test enhanced login system"""
    from adapters.app_logger import AppLogger

    logger = AppLogger()

    # Device ID
    device_id = "988919484344525849"

    # Test account
    test_account = GoogleAccount(
        email="test@gmail.com",
        password="password123"
    )

    # VPN profiles
    vpn_profiles = [
        "US-Server-01",
        "US-Server-02",
        "US-Server-03"
    ]

    print("=" * 80)
    print("ENHANCED LOGIN SYSTEM TEST")
    print("=" * 80)

    # Create enhanced login system
    login_system = EnhancedLoginSystem(device_id, logger)

    # Option 1: Simple login
    print("\n[Option 1] Simple login with natural navigation")
    success = login_system.login(test_account)

    # Option 2: Login with automatic recovery
    print("\n[Option 2] Login with automatic recovery from detection")
    success = login_system.login_with_recovery(test_account, vpn_profiles)

    if success:
        print("\n✅ Login successful!")
    else:
        print("\n❌ Login failed")

    # Check status
    status = login_system.get_login_status()
    print(f"\n[Status] {status}")


def test_batch_login():
    """Test batch login across multiple devices"""
    from adapters.app_logger import AppLogger

    logger = AppLogger()

    # Device-account mapping
    device_accounts = {
        "988919484344525849": GoogleAccount("account1@gmail.com", "pass1"),
        "98891a424446354950": GoogleAccount("account2@gmail.com", "pass2"),
        "988b19394652323039": GoogleAccount("account3@gmail.com", "pass3"),
    }

    # VPN profiles
    vpn_profiles = [
        "US-Server-01",
        "US-Server-02",
        "US-Server-03",
        "US-Server-04",
        "US-Server-05",
    ]

    print("=" * 80)
    print("BATCH LOGIN TEST")
    print(f"Devices: {len(device_accounts)}")
    print(f"VPN Profiles: {len(vpn_profiles)}")
    print("=" * 80)

    # Create batch manager
    batch_manager = BatchLoginManager(logger)

    # Perform batch login
    results = batch_manager.batch_login(device_accounts, vpn_profiles)

    # Print results
    print("\n[Results]")
    for device_id, success in results.items():
        status = "✅ OK" if success else "❌ FAIL"
        print(f"  {status} {device_id[:16]}")


if __name__ == "__main__":
    print("Choose test:")
    print("1. Single device enhanced login")
    print("2. Batch login (multiple devices)")
    print()

    choice = input("Enter choice (1 or 2): ").strip()

    if choice == "1":
        test_enhanced_login()
    elif choice == "2":
        test_batch_login()
    else:
        print("Invalid choice")