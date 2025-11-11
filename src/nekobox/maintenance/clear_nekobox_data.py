"""
Clear NekoBox App Data on All Devices
모든 기기의 NekoBox 앱데이터를 삭제하여 깨끗한 상태로 만들기
"""

import subprocess
import time
from typing import List, Tuple


class NekoBoxDataClearer:
    """Clear NekoBox app data across multiple devices"""

    def __init__(self, adb_path: str = None):
        self.adb_path = adb_path or r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        self.nekobox_package = "moe.nb4a"

    def get_connected_devices(self) -> List[str]:
        """Get list of connected devices (excluding offline)"""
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

    def clear_app_data(self, device_id: str) -> Tuple[str, bool, str]:
        """
        Clear NekoBox app data on a single device

        Returns: (device_id, success, message)
        """
        print(f"\n[CLEAR] Device: {device_id}")

        try:
            # Force stop the app first
            stop_cmd = [
                self.adb_path, '-s', device_id, 'shell',
                f'am force-stop {self.nekobox_package}'
            ]
            subprocess.run(stop_cmd, capture_output=True, text=True, timeout=10)
            print(f"  [OK] App stopped")
            time.sleep(0.5)

            # Clear app data
            clear_cmd = [
                self.adb_path, '-s', device_id, 'shell',
                f'pm clear {self.nekobox_package}'
            ]
            result = subprocess.run(clear_cmd, capture_output=True, text=True, timeout=10)

            if 'Success' in result.stdout:
                print(f"  [OK] App data cleared")
                return (device_id, True, "App data cleared successfully")
            else:
                print(f"  [WARN] Clear command output: {result.stdout.strip()}")
                return (device_id, False, f"Unexpected output: {result.stdout.strip()}")

        except subprocess.TimeoutExpired:
            print(f"  [ERROR] Timeout")
            return (device_id, False, "Command timeout")
        except Exception as e:
            print(f"  [ERROR] Exception: {e}")
            return (device_id, False, f"Exception: {str(e)}")

    def verify_clean_state(self, device_id: str) -> bool:
        """
        Verify that NekoBox is in clean state (no profiles)

        Returns: True if clean, False otherwise
        """
        try:
            # Launch NekoBox
            launch_cmd = [
                self.adb_path, '-s', device_id, 'shell',
                f'am start -n {self.nekobox_package}/io.nekohasekai.sagernet.ui.MainActivity'
            ]
            subprocess.run(launch_cmd, capture_output=True, text=True, timeout=10)
            time.sleep(2)

            # Dump UI and check for profiles
            dump_cmd = [
                self.adb_path, '-s', device_id, 'shell',
                'uiautomator dump /sdcard/verify_clean.xml && cat /sdcard/verify_clean.xml'
            ]
            result = subprocess.run(dump_cmd, capture_output=True, text=True, timeout=10)

            # Check if our test profile exists
            if '211.254.24.43:4020' in result.stdout:
                print(f"  [WARN] Profile still exists!")
                return False
            else:
                print(f"  [OK] Clean state verified")
                return True

        except Exception as e:
            print(f"  [ERROR] Verification failed: {e}")
            return False

    def clear_all_devices(self, devices: List[str], verify: bool = True):
        """Clear app data on all devices"""
        print("\n" + "="*60)
        print("NEKOBOX APP DATA CLEAR")
        print("="*60)
        print(f"Target devices: {len(devices)}")
        print(f"Package: {self.nekobox_package}")
        print(f"Verification: {'Enabled' if verify else 'Disabled'}")
        print("="*60)

        results = []
        for i, device_id in enumerate(devices, 1):
            print(f"\n[{i}/{len(devices)}] Clearing: {device_id}")
            result = self.clear_app_data(device_id)
            results.append(result)
            time.sleep(0.5)

        # Summary
        success_count = sum(1 for _, success, _ in results if success)
        fail_count = len(results) - success_count

        print("\n" + "="*60)
        print("CLEAR SUMMARY")
        print("="*60)
        print(f"Total: {len(results)} devices")
        print(f"[SUCCESS] {success_count} devices cleared")
        print(f"[FAILED] {fail_count} devices")

        if fail_count > 0:
            print("\nFailed devices:")
            for device_id, success, message in results:
                if not success:
                    print(f"  - {device_id}: {message}")

        # Verification (optional)
        if verify and success_count > 0:
            print("\n" + "="*60)
            print("VERIFICATION")
            print("="*60)

            verified = 0
            for device_id, success, _ in results:
                if success:
                    print(f"\n[VERIFY] {device_id}")
                    if self.verify_clean_state(device_id):
                        verified += 1

            print(f"\n[RESULT] {verified}/{success_count} devices verified clean")

        return results


def main():
    """Main function"""
    clearer = NekoBoxDataClearer()

    # Get connected devices
    print("[INFO] Scanning for connected devices...")
    devices = clearer.get_connected_devices()

    if not devices:
        print("[ERROR] No devices connected!")
        return

    print(f"\n[INFO] Found {len(devices)} connected device(s):")
    for i, device_id in enumerate(devices, 1):
        print(f"  {i}. {device_id}")

    # Confirm
    print("\n" + "="*60)
    print("WARNING: This will DELETE all NekoBox data!")
    print("="*60)
    print("This includes:")
    print("  - All profiles")
    print("  - All settings")
    print("  - All app data")
    print()

    confirm = input("Proceed with data clear? (yes/no): ").strip().lower()

    if confirm != 'yes':
        print("\n[CANCELLED] Operation cancelled by user")
        return

    # Clear all devices
    results = clearer.clear_all_devices(devices, verify=True)

    print("\n[INFO] All operations completed!")


if __name__ == "__main__":
    main()
