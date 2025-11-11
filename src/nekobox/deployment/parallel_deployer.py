"""
Automatic Parallel Deployment - All Devices
모든 연결된 기기에 병렬로 자동 배포
"""

import sys
import time
import subprocess
import concurrent.futures
from pathlib import Path
from typing import List, Tuple

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))


class AutoParallelDeployer:
    """Automatic parallel deployment without user interaction"""

    def __init__(self, adb_path: str = None):
        self.adb_path = adb_path or r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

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
                if status == 'device':  # Only 'device', not 'offline'
                    devices.append(device_id)

        return devices

    def deploy_to_single_device(self, device_id: str, profile_config: dict) -> Tuple[str, bool, str, float]:
        """
        Deploy NekoBox profile to a single device

        Returns: (device_id, success, message, duration)
        """
        start_time = time.time()

        print(f"\n{'='*60}")
        print(f"[START] Device: {device_id}")
        print(f"{'='*60}")

        try:
            from ..profile_creator import RobustNekoBoxAutomation

            automation = RobustNekoBoxAutomation(device_id)

            # Create profile
            success = automation.create_socks5_profile(
                server=profile_config['server'],
                port=profile_config['port'],
                username=profile_config.get('username', ''),
                password=profile_config.get('password', '')
            )

            duration = time.time() - start_time

            if success:
                print(f"[SUCCESS] {device_id} - Profile created in {duration:.1f}s!")
                return (device_id, True, "Profile created successfully", duration)
            else:
                print(f"[FAILED] {device_id} - Profile creation failed after {duration:.1f}s")
                return (device_id, False, "Profile creation failed", duration)

        except Exception as e:
            duration = time.time() - start_time
            print(f"[ERROR] {device_id} - Exception: {e}")
            return (device_id, False, f"Exception: {str(e)}", duration)

    def deploy_parallel(self, devices: List[str], profile_config: dict, max_workers: int = 5):
        """Deploy to all devices in parallel"""
        print("\n" + "="*60)
        print("AUTOMATIC PARALLEL DEPLOYMENT")
        print("="*60)
        print(f"Target devices: {len(devices)}")
        print(f"Max parallel workers: {max_workers}")
        print(f"Profile: {profile_config['server']}:{profile_config['port']}")
        print(f"Username: {profile_config.get('username', 'N/A')}")
        print("="*60)
        print()

        start_time = time.time()
        results = []

        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_device = {
                executor.submit(self.deploy_to_single_device, device_id, profile_config): device_id
                for device_id in devices
            }

            completed = 0
            for future in concurrent.futures.as_completed(future_to_device):
                completed += 1
                device_id = future_to_device[future]
                try:
                    result = future.result()
                    results.append(result)
                    print(f"\n[PROGRESS] {completed}/{len(devices)} devices completed")
                except Exception as e:
                    print(f"[ERROR] {device_id} generated exception: {e}")
                    results.append((device_id, False, f"Exception: {str(e)}", 0))

        total_duration = time.time() - start_time
        return results, total_duration

    def print_summary(self, results: List[Tuple[str, bool, str, float]], total_duration: float):
        """Print detailed deployment summary"""
        print("\n" + "="*60)
        print("DEPLOYMENT SUMMARY")
        print("="*60)

        success_count = sum(1 for _, success, _, _ in results if success)
        fail_count = len(results) - success_count
        success_rate = (success_count / len(results) * 100) if results else 0

        print(f"\nTotal Duration: {total_duration:.1f}s")
        print(f"Total Devices: {len(results)}")
        print(f"[SUCCESS] {success_count} devices ({success_rate:.1f}%)")
        print(f"[FAILED] {fail_count} devices")

        if success_count > 0:
            print("\nSuccessful Devices:")
            for device_id, success, message, duration in results:
                if success:
                    print(f"  [OK] {device_id} ({duration:.1f}s)")

        if fail_count > 0:
            print("\nFailed Devices:")
            for device_id, success, message, duration in results:
                if not success:
                    print(f"  [FAIL] {device_id}: {message}")

        # Calculate average time for successful deployments
        success_times = [duration for _, success, _, duration in results if success]
        if success_times:
            avg_time = sum(success_times) / len(success_times)
            print(f"\nAverage time per device: {avg_time:.1f}s")

        print("\n" + "="*60)


def main():
    """Main function - automatic parallel deployment"""

    # Profile configuration (same as test configuration)
    profile_config = {
        'server': '211.254.24.43',
        'port': 4020,
        'username': 'nicegolf',
        'password': '1234'
    }

    deployer = AutoParallelDeployer()

    # Get connected devices
    print("[INFO] Scanning for connected devices...")
    devices = deployer.get_connected_devices()

    if not devices:
        print("[ERROR] No devices connected!")
        return

    print(f"\n[INFO] Found {len(devices)} connected device(s):")
    for i, device_id in enumerate(devices, 1):
        print(f"  {i}. {device_id}")

    # Confirm deployment
    print("\n" + "="*60)
    print("WARNING: This will deploy to ALL devices in parallel!")
    print("="*60)
    print(f"Profile: {profile_config['server']}:{profile_config['port']}")
    print(f"Username: {profile_config['username']}")
    print(f"Password: {'*' * len(profile_config['password'])}")
    print()

    confirm = input("Proceed with deployment? (yes/no): ").strip().lower()

    if confirm != 'yes':
        print("\n[CANCELLED] Deployment cancelled by user")
        return

    # Deploy in parallel
    print("\n[START] Starting parallel deployment...")
    results, total_duration = deployer.deploy_parallel(devices, profile_config, max_workers=5)

    # Print summary
    deployer.print_summary(results, total_duration)


if __name__ == "__main__":
    main()
