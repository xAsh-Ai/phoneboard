"""
Deploy NekoBox Profiles to All 16 Devices with Correct IPs
각 기기에 할당된 올바른 IP로 NekoBox 프로필 배포
"""

import sys
import json
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.nekobox.deployment.batch_deployer import BatchNekoBoxDeployment


def main():
    """Deploy to all 16 devices with correct proxy assignments"""

    # Load proxy assignments
    assignments_file = Path("proxy_assignments.json")

    if not assignments_file.exists():
        print("[ERROR] proxy_assignments.json not found!")
        return False

    with open(assignments_file, 'r', encoding='utf-8') as f:
        assignments = json.load(f)

    print("=" * 80)
    print("DEPLOYING NEKOBOX PROFILES TO ALL 16 DEVICES")
    print("=" * 80)
    print(f"Total devices: {len(assignments)}")
    print()

    # Create deployer
    deployer = BatchNekoBoxDeployment()

    # Get connected devices
    connected_devices = deployer.get_connected_devices()
    print(f"Connected devices: {len(connected_devices)}")

    # Filter to only devices in assignments
    devices_to_deploy = [d for d in connected_devices if d in assignments]

    print(f"Devices to deploy: {len(devices_to_deploy)}")
    print()

    if not devices_to_deploy:
        print("[ERROR] No assigned devices are connected!")
        return False

    # Show deployment plan
    print("Deployment Plan:")
    print("-" * 80)
    for i, device_id in enumerate(devices_to_deploy, 1):
        config = assignments[device_id]
        print(f"{i:2}. {device_id[-4:]}: {config['server']}:{config['port']}")
    print()

    # Ask for confirmation
    response = input("Proceed with deployment? (yes/no): ").strip().lower()
    if response != 'yes':
        print("[CANCELLED] Deployment cancelled by user")
        return False

    print()
    print("=" * 80)
    print("STARTING DEPLOYMENT...")
    print("=" * 80)
    print()

    # Deploy sequentially
    results = []
    for i, device_id in enumerate(devices_to_deploy, 1):
        config = assignments[device_id]

        print(f"\n[{i}/{len(devices_to_deploy)}] Device: {device_id}")
        print(f"  Proxy: {config['server']}:{config['port']}")

        try:
            # Standardize display
            deployer.standardize_display_settings(device_id)

            # Deploy profile
            from src.nekobox.profile_creator import RobustNekoBoxAutomation
            automation = RobustNekoBoxAutomation(device_id)

            success = automation.create_socks5_profile(
                server=config['server'],
                port=str(config['port']),
                username=config['username'],
                password=config['password']
            )

            if success:
                print(f"  [SUCCESS] Profile created")
                results.append((device_id, True, "Success"))
            else:
                print(f"  [FAILED] Profile creation failed")
                results.append((device_id, False, "Creation failed"))

        except Exception as e:
            print(f"  [ERROR] Exception: {e}")
            results.append((device_id, False, f"Exception: {str(e)}"))

    # Summary
    print()
    print("=" * 80)
    print("DEPLOYMENT SUMMARY")
    print("=" * 80)

    success_count = sum(1 for _, success, _ in results if success)

    print(f"Total: {len(results)}")
    print(f"Success: {success_count}")
    print(f"Failed: {len(results) - success_count}")
    print(f"Success Rate: {success_count/len(results)*100:.1f}%")
    print()

    # Show results
    print("Device Results:")
    for device_id, success, message in results:
        status = "OK" if success else "FAIL"
        config = assignments[device_id]
        print(f"  [{status}] {device_id[-4:]}: {config['server']}:{config['port']} - {message}")

    print("=" * 80)

    return success_count == len(results)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
