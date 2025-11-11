"""
Device Environment Standardization Script
모든 연결된 기기의 환경을 표준화하여 일관된 자동화 환경 구축

Target: 60-100 devices support
"""

import subprocess
import time
from typing import List, Tuple


class DeviceStandardizer:
    """Standardize device environment settings for automation"""

    # Standard environment configuration
    STANDARD_LOCALE = "ko-KR"
    STANDARD_TIMEZONE = "Asia/Seoul"
    AUTO_ROTATION_OFF = "0"
    USER_ROTATION_PORTRAIT = "0"

    def __init__(self, adb_path: str = None):
        self.adb_path = adb_path or r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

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

    def get_device_info(self, device_id: str) -> dict:
        """Get current device environment settings"""
        try:
            # Locale
            locale = subprocess.run(
                [self.adb_path, '-s', device_id, 'shell', 'getprop persist.sys.locale'],
                capture_output=True, text=True, timeout=5
            ).stdout.strip()

            # Density
            density_output = subprocess.run(
                [self.adb_path, '-s', device_id, 'shell', 'wm density'],
                capture_output=True, text=True, timeout=5
            ).stdout

            # Auto-rotation
            auto_rotation = subprocess.run(
                [self.adb_path, '-s', device_id, 'shell',
                 'settings get system accelerometer_rotation'],
                capture_output=True, text=True, timeout=5
            ).stdout.strip()

            # Android version
            android_version = subprocess.run(
                [self.adb_path, '-s', device_id, 'shell',
                 'getprop ro.build.version.release'],
                capture_output=True, text=True, timeout=5
            ).stdout.strip()

            # Screen resolution
            size_output = subprocess.run(
                [self.adb_path, '-s', device_id, 'shell', 'wm size'],
                capture_output=True, text=True, timeout=5
            ).stdout

            return {
                'locale': locale,
                'density': density_output,
                'auto_rotation': auto_rotation,
                'android_version': android_version,
                'screen_size': size_output,
            }

        except Exception as e:
            return {'error': str(e)}

    def standardize_device(self, device_id: str, reboot: bool = True) -> Tuple[str, bool, str]:
        """
        Standardize a single device environment

        Returns: (device_id, success, message)
        """
        print(f"\n[STANDARDIZE] Device: {device_id}")

        try:
            # Get current settings
            info = self.get_device_info(device_id)
            print(f"  [CURRENT] Locale: {info.get('locale', 'unknown')}")
            print(f"  [CURRENT] Auto-rotation: {info.get('auto_rotation', 'unknown')}")

            # Apply standard settings
            commands = [
                f"setprop persist.sys.locale {self.STANDARD_LOCALE}",
                f"settings put system accelerometer_rotation {self.AUTO_ROTATION_OFF}",
                f"settings put system user_rotation {self.USER_ROTATION_PORTRAIT}",
                "wm density reset",  # Reset any override
            ]

            for cmd in commands:
                subprocess.run(
                    [self.adb_path, '-s', device_id, 'shell', cmd],
                    capture_output=True, text=True, timeout=10
                )
                time.sleep(0.2)

            print(f"  [OK] Settings applied")
            print(f"  [NEW] Locale: {self.STANDARD_LOCALE}")
            print(f"  [NEW] Auto-rotation: OFF")
            print(f"  [NEW] Density: RESET")

            if reboot:
                print(f"  [REBOOT] Rebooting device...")
                subprocess.run(
                    [self.adb_path, '-s', device_id, 'reboot'],
                    capture_output=True, text=True, timeout=5
                )
                return (device_id, True, "Standardized (reboot required)")
            else:
                return (device_id, True, "Standardized (manual reboot recommended)")

        except Exception as e:
            print(f"  [ERROR] {e}")
            return (device_id, False, f"Exception: {str(e)}")

    def standardize_all(self, devices: List[str], reboot: bool = True):
        """Standardize all devices"""
        print("\n" + "="*60)
        print("DEVICE ENVIRONMENT STANDARDIZATION")
        print("="*60)
        print(f"Target devices: {len(devices)}")
        print(f"Standard locale: {self.STANDARD_LOCALE}")
        print(f"Auto-rotation: OFF")
        print(f"Reboot: {'Yes' if reboot else 'No'}")
        print("="*60)

        results = []
        for i, device_id in enumerate(devices, 1):
            print(f"\n[{i}/{len(devices)}] Processing: {device_id}")
            result = self.standardize_device(device_id, reboot)
            results.append(result)

            if reboot:
                # Wait a bit between reboots to avoid overload
                if i < len(devices):
                    print(f"  [WAIT] Waiting 5 seconds before next device...")
                    time.sleep(5)

        # Summary
        success_count = sum(1 for _, success, _ in results if success)
        fail_count = len(results) - success_count

        print("\n" + "="*60)
        print("STANDARDIZATION SUMMARY")
        print("="*60)
        print(f"Total: {len(results)} devices")
        print(f"[SUCCESS] {success_count} devices")
        print(f"[FAILED] {fail_count} devices")

        if fail_count > 0:
            print("\nFailed devices:")
            for device_id, success, message in results:
                if not success:
                    print(f"  - {device_id}: {message}")

        if reboot:
            print("\n[INFO] All devices rebooting. Wait 30-60 seconds before testing.")
        else:
            print("\n[INFO] Manual reboot required for changes to take effect.")

        return results

    def verify_standardization(self, device_id: str) -> bool:
        """Verify device has standard settings"""
        info = self.get_device_info(device_id)

        checks = {
            'Locale': info.get('locale') == self.STANDARD_LOCALE,
            'Auto-rotation': info.get('auto_rotation') == self.AUTO_ROTATION_OFF,
        }

        print(f"\n[VERIFY] Device: {device_id}")
        all_passed = True
        for check_name, passed in checks.items():
            status = "[OK]" if passed else "[FAIL]"
            print(f"  {status} {check_name}")
            if not passed:
                all_passed = False

        return all_passed


def main():
    """Main function"""
    standardizer = DeviceStandardizer()

    # Get connected devices
    print("[INFO] Scanning for connected devices...")
    devices = standardizer.get_connected_devices()

    if not devices:
        print("[ERROR] No devices connected!")
        return

    print(f"\n[INFO] Found {len(devices)} connected device(s):")
    for i, device_id in enumerate(devices, 1):
        print(f"  {i}. {device_id}")

    # Show current settings
    print("\n" + "="*60)
    print("CURRENT DEVICE SETTINGS")
    print("="*60)
    for device_id in devices:
        info = standardizer.get_device_info(device_id)
        print(f"\nDevice: {device_id}")
        print(f"  Locale: {info.get('locale', 'unknown')}")
        print(f"  Auto-rotation: {info.get('auto_rotation', 'unknown')}")
        print(f"  Android: {info.get('android_version', 'unknown')}")

    # Confirm standardization
    print("\n" + "="*60)
    print("WARNING: This will standardize ALL devices!")
    print("="*60)
    print(f"Standard locale: {DeviceStandardizer.STANDARD_LOCALE}")
    print("Auto-rotation: OFF")
    print("Density: RESET to default")
    print("Devices will REBOOT")
    print()

    confirm = input("Proceed with standardization? (yes/no): ").strip().lower()

    if confirm != 'yes':
        print("\n[CANCELLED] Standardization cancelled by user")
        return

    # Standardize all devices
    results = standardizer.standardize_all(devices, reboot=True)

    # Wait for reboots
    print("\n[WAIT] Waiting 60 seconds for all devices to reboot...")
    time.sleep(60)

    # Verify standardization
    print("\n" + "="*60)
    print("VERIFICATION")
    print("="*60)

    verified = 0
    for device_id, success, _ in results:
        if success:
            # Check if device is online
            check = subprocess.run(
                [standardizer.adb_path, '-s', device_id, 'shell', 'echo alive'],
                capture_output=True, text=True, timeout=5
            )
            if 'alive' in check.stdout:
                if standardizer.verify_standardization(device_id):
                    verified += 1
            else:
                print(f"\n[WARN] Device {device_id} not online yet")

    success_count = sum(1 for _, success, _ in results if success)
    print(f"\n[RESULT] {verified}/{success_count} devices verified")


if __name__ == "__main__":
    main()