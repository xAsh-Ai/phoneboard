"""
Deploy NekoBox profiles to ALL connected devices
Direct execution without prompts
"""

from batch_nekobox_deployment import BatchNekoBoxDeployment

def main():
    """Deploy to all devices directly"""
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

    # Run sequential deployment (safer for 15 devices)
    print("\n[INFO] Starting sequential deployment to ALL devices...")
    results = deployer.deploy_batch_sequential(devices, profile_config)
    deployer.print_summary(results)


if __name__ == "__main__":
    main()
