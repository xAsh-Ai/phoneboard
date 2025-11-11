"""
Batch Deploy NekoBox SOCKS5 Profiles to All Devices
Uses production-verified RobustNekoBoxAutomation with parallel execution
"""

import sys
sys.path.insert(0, 'src')

from nekobox.profile_creator import RobustNekoBoxAutomation
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

# All connected devices (excluding offline)
DEVICES = [
    "988919484344525849",  # 5849
    "98891a424446354950",  # 4950 (already fixed, will verify)
    "988954364953444545",  # 4545
    "98895a375353353938",  # 3938
    "98895a45475043504e",  # 504e
    "98895a45554b325652",  # 5652
    "98895a463343344756",  # 4756
    # "98896a33495647535a",  # 535a - OFFLINE, skip
    "98899a44503039374d",  # 374d
    "9889db45464e485044",  # 5044
    "988a1b325757493438",  # 3438
    "988a1b33474d505058",  # 5058
    "988b19394652323039",  # 3039
    "988b5a305a48415330",  # 5330
    "988b5a364e3737435a",  # 435a
    "988b5c353651394242",  # 4242
]

# Profile configuration
PROFILE_CONFIG = {
    "server": "211.254.24.43",
    "port": 4020,
    "username": "nicegolf",
    "password": "1234"
}


def deploy_to_device(device_id):
    """Deploy profile to single device"""
    device_short = device_id[-4:]  # Last 4 digits for display

    try:
        print(f"[START] Device {device_short}: Deploying profile...")

        automation = RobustNekoBoxAutomation(device_id)
        success = automation.create_socks5_profile(**PROFILE_CONFIG)

        if success:
            print(f"[SUCCESS] Device {device_short}: Profile verified ✓")
            return (device_id, True, "Success")
        else:
            print(f"[FAILED] Device {device_short}: Profile creation failed")
            return (device_id, False, "Creation failed")

    except Exception as e:
        print(f"[ERROR] Device {device_short}: {str(e)[:50]}")
        return (device_id, False, f"Exception: {str(e)[:50]}")


def main():
    """Main deployment orchestrator"""

    print("=" * 80)
    print("NekoBox SOCKS5 Profile - Batch Deployment")
    print("=" * 80)

    print(f"\n[CONFIG] Target Profile:")
    print(f"  - Server: {PROFILE_CONFIG['server']}:{PROFILE_CONFIG['port']}")
    print(f"  - Protocol: SOCKS5")
    print(f"  - Username: {PROFILE_CONFIG['username']}")

    print(f"\n[INFO] Devices to deploy: {len(DEVICES)}")
    print(f"[INFO] Parallel workers: 5")
    print(f"[INFO] Estimated time: {len(DEVICES) * 2 // 5} minutes\n")

    start_time = time.time()
    results = []

    # Deploy in parallel (max 5 concurrent)
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(deploy_to_device, device): device for device in DEVICES}

        for future in as_completed(futures):
            device_id, success, message = future.result()
            results.append((device_id, success, message))

    # Summary
    elapsed = time.time() - start_time
    success_count = sum(1 for _, success, _ in results if success)
    fail_count = len(results) - success_count

    print("\n" + "=" * 80)
    print("Deployment Summary")
    print("=" * 80)

    print(f"\n[STATS]")
    print(f"  Total Devices: {len(DEVICES)}")
    print(f"  Successful: {success_count}")
    print(f"  Failed: {fail_count}")
    print(f"  Success Rate: {success_count * 100 // len(DEVICES)}%")
    print(f"  Time Elapsed: {elapsed:.1f}s")

    if fail_count > 0:
        print(f"\n[FAILED DEVICES]")
        for device_id, success, message in results:
            if not success:
                print(f"  - {device_id[-4:]}: {message}")

    print("\n" + "=" * 80)

    return success_count == len(DEVICES)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
