"""
Batch NekoBox Profile Deployment
모든 연결된 기기에 동일한 SOCKS5 프로필 일괄 배포
"""

import sys
import time
import subprocess
import concurrent.futures
from pathlib import Path
from typing import List, Tuple

# Import from src package
from src.utils.safe_confirm_handler import SafeConfirmHandler


class BatchNekoBoxDeployment:
    """Batch deployment for NekoBox profiles"""

    def __init__(self, adb_path: str = None):
        self.adb_path = adb_path or r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        self.results = {}

    def get_connected_devices(self) -> List[str]:
        """Get list of connected devices"""
        result = subprocess.run(
            [self.adb_path, 'devices'],
            capture_output=True,
            text=True,
            timeout=10
        )

        devices = []
        for line in result.stdout.split('\n')[1:]:
            line = line.strip()
            if line and '\t' in line:
                device_id, status = line.split('\t')
                if status == 'device':
                    devices.append(device_id)

        return devices

    def standardize_display_settings(self, device_id: str) -> bool:
        """
        Standardize device display settings for consistent UI element detection

        Sets: density=560, font_scale=1.1 (Samsung Galaxy S9 standard)

        Returns: True if successful, False otherwise
        """
        try:
            print(f"  [STANDARDIZE] Configuring display settings...")

            # Set display density
            result = subprocess.run(
                [self.adb_path, '-s', device_id, 'shell', 'wm', 'density', '560'],
                capture_output=True,
                text=True,
                timeout=5
            )

            # Set font scale
            result = subprocess.run(
                [self.adb_path, '-s', device_id, 'shell', 'settings', 'put', 'system', 'font_scale', '1.1'],
                capture_output=True,
                text=True,
                timeout=5
            )

            print(f"  [OK] Display standardized: density=560, font_scale=1.1")
            return True

        except Exception as e:
            print(f"  [WARN] Standardization failed: {e}")
            return False

    def deploy_to_single_device(self, device_id: str, profile_config: dict) -> Tuple[str, bool, str]:
        """
        Deploy NekoBox profile to a single device

        Returns: (device_id, success, message)
        """
        print(f"\n{'='*60}")
        print(f"[START] Device: {device_id}")
        print(f"{'='*60}")

        try:
            # Standardize display settings first
            self.standardize_display_settings(device_id)

            from ..profile_creator import RobustNekoBoxAutomation

            automation = RobustNekoBoxAutomation(device_id)

            # Create profile
            success = automation.create_socks5_profile(
                server=profile_config['server'],
                port=profile_config['port'],
                username=profile_config.get('username', ''),
                password=profile_config.get('password', '')
            )

            if success:
                print(f"[SUCCESS] {device_id} - Profile created!")
                return (device_id, True, "Profile created successfully")
            else:
                print(f"[FAILED] {device_id} - Profile creation failed")
                return (device_id, False, "Profile creation failed")

        except Exception as e:
            print(f"[ERROR] {device_id} - Exception: {e}")
            return (device_id, False, f"Exception: {str(e)}")

    def deploy_batch_sequential(self, devices: List[str], profile_config: dict, auto_retry: bool = True):
        """
        Deploy to devices sequentially (safer, slower)

        Args:
            devices: List of device IDs
            profile_config: Profile configuration
            auto_retry: If True, automatically detect and deploy to newly connected devices
        """
        print("\n" + "="*60)
        print("BATCH DEPLOYMENT - SEQUENTIAL MODE")
        if auto_retry:
            print("Auto-retry: ENABLED (will detect newly connected devices)")
        print("="*60)
        print(f"Target devices: {len(devices)}")
        print(f"Profile: {profile_config['server']}:{profile_config['port']}")
        print()

        # Track initial device set
        initial_devices = set(devices)

        results = []
        for i, device_id in enumerate(devices, 1):
            print(f"\n[{i}/{len(devices)}] Processing: {device_id}")
            result = self.deploy_to_single_device(device_id, profile_config)
            results.append(result)
            time.sleep(2)  # Delay between devices

        # Auto-retry: Check for newly connected devices
        if auto_retry:
            print("\n" + "="*60)
            print("[AUTO-RETRY] Checking for newly connected devices...")
            print("="*60)

            current_devices = set(self.get_connected_devices())
            new_devices = current_devices - initial_devices

            if new_devices:
                print(f"[FOUND] {len(new_devices)} new device(s) connected:")
                for device_id in new_devices:
                    print(f"  - {device_id}")
                print()
                print("[ACTION] Deploying to new devices...")

                for device_id in new_devices:
                    print(f"\n[NEW] Processing: {device_id}")
                    result = self.deploy_to_single_device(device_id, profile_config)
                    results.append(result)
                    time.sleep(2)
            else:
                print("[INFO] No new devices detected")

        return results

    def deploy_batch_parallel(self, devices: List[str], profile_config: dict, max_workers: int = 4):
        """Deploy to devices in parallel (faster, but may cause issues)"""
        print("\n" + "="*60)
        print("BATCH DEPLOYMENT - PARALLEL MODE")
        print("="*60)
        print(f"Target devices: {len(devices)}")
        print(f"Max parallel workers: {max_workers}")
        print(f"Profile: {profile_config['server']}:{profile_config['port']}")
        print()

        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_device = {
                executor.submit(self.deploy_to_single_device, device_id, profile_config): device_id
                for device_id in devices
            }

            for future in concurrent.futures.as_completed(future_to_device):
                device_id = future_to_device[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    print(f"[ERROR] {device_id} generated exception: {e}")
                    results.append((device_id, False, f"Exception: {str(e)}"))

        return results

    def print_summary(self, results: List[Tuple[str, bool, str]]):
        """Print deployment summary"""
        print("\n" + "="*60)
        print("DEPLOYMENT SUMMARY")
        print("="*60)

        success_count = sum(1 for _, success, _ in results if success)
        fail_count = len(results) - success_count

        print(f"\nTotal devices: {len(results)}")
        print(f"[SUCCESS] {success_count} devices")
        print(f"[FAILED] {fail_count} devices")

        if fail_count > 0:
            print("\nFailed devices:")
            for device_id, success, message in results:
                if not success:
                    print(f"  - {device_id}: {message}")

        print("\nSuccessful devices:")
        for device_id, success, message in results:
            if success:
                print(f"  [OK] {device_id}")


def main():
    """Main function"""
    # Profile configuration
    profile_config = {
        'server': '211.254.24.43',
        'port': 4020,
        'username': 'nicegolf',
        'password': '1234'
    }

    deployer = BatchNekoBoxDeployment()

    # Get connected devices
    devices = deployer.get_connected_devices()

    if not devices:
        print("[ERROR] No devices connected!")
        return

    print(f"\n[INFO] Found {len(devices)} connected device(s)")
    for i, device_id in enumerate(devices, 1):
        print(f"  {i}. {device_id}")

    # Ask user for deployment mode
    print("\n" + "="*60)
    print("Deployment Options:")
    print("="*60)
    print("1. Sequential (Safer, slower - one by one)")
    print("2. Parallel (Faster, 4 devices at once)")
    print("3. Test on first 3 devices only")
    print("4. Cancel")

    choice = input("\nSelect option (1-4): ").strip()

    if choice == '1':
        # Sequential deployment
        results = deployer.deploy_batch_sequential(devices, profile_config)
        deployer.print_summary(results)

    elif choice == '2':
        # Parallel deployment
        results = deployer.deploy_batch_parallel(devices, profile_config, max_workers=4)
        deployer.print_summary(results)

    elif choice == '3':
        # Test on first 3 devices
        test_devices = devices[:3]
        print(f"\n[TEST] Deploying to first {len(test_devices)} devices...")
        results = deployer.deploy_batch_sequential(test_devices, profile_config)
        deployer.print_summary(results)

    elif choice == '4':
        print("\n[CANCELLED] Deployment cancelled by user")

    else:
        print("\n[ERROR] Invalid choice!")


if __name__ == "__main__":
    main()
