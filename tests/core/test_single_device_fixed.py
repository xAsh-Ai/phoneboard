"""
Test Fixed ProfileCreator on Single Device
테스트: 수정된 ProfileCreator로 단일 기기 배포
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.nekobox.profile_creator import RobustNekoBoxAutomation
from src.nekobox.deployment.batch_deployer import BatchNekoBoxDeployment


def test_single_device_deployment():
    """Test deployment with fixed ProfileCreator"""

    # Test configuration
    device_id = "98896a33495647535a"
    proxy_config = {
        'server': '211.254.24.43',
        'port': '4020',
        'username': 'nicegolf',
        'password': '1234'
    }

    print("=" * 80)
    print("TESTING FIXED PROFILECREATOR - SINGLE DEVICE")
    print("=" * 80)
    print(f"Device: {device_id}")
    print(f"Proxy: {proxy_config['server']}:{proxy_config['port']}")
    print(f"Auth: {proxy_config['username']} / {proxy_config['password']}")
    print()

    # Step 1: Standardize display settings
    print("[STEP 1] Standardizing display settings...")
    try:
        deployer = BatchNekoBoxDeployment()
        deployer.standardize_display_settings(device_id)
        print("[SUCCESS] Display settings standardized")
    except Exception as e:
        print(f"[ERROR] Failed to standardize: {e}")
        return False

    print()

    # Step 2: Deploy NekoBox profile
    print("[STEP 2] Deploying NekoBox profile...")
    automation = RobustNekoBoxAutomation(device_id)

    try:
        success = automation.create_socks5_profile(
            server=proxy_config['server'],
            port=proxy_config['port'],
            username=proxy_config['username'],
            password=proxy_config['password']
        )

        if success:
            print()
            print("=" * 80)
            print("[DEPLOYMENT SUCCESS]")
            print("=" * 80)
            print(f"✅ Profile created on device {device_id}")
            print(f"✅ Server: {proxy_config['server']}:{proxy_config['port']}")
            print(f"✅ Authentication: {proxy_config['username']} (username set)")
            print(f"✅ Password: {'*' * len(proxy_config['password'])} (password set)")
            print()
            print("Next steps:")
            print("1. Check NekoBox app on device for profile")
            print("2. Verify username/password are set")
            print("3. Try connecting VPN")
            print("=" * 80)
            return True
        else:
            print()
            print("=" * 80)
            print("[DEPLOYMENT FAILED]")
            print("=" * 80)
            print(f"❌ Profile creation failed on device {device_id}")
            print()
            print("Check the logs above for:")
            print("- [ABORT] messages indicating which step failed")
            print("- [ERROR] messages showing selector failures")
            print("- [RETRY] messages showing UI tree issues")
            print("=" * 80)
            return False

    except Exception as e:
        print()
        print("=" * 80)
        print("[EXCEPTION]")
        print("=" * 80)
        print(f"❌ Exception during deployment: {e}")
        print("=" * 80)
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_single_device_deployment()
    sys.exit(0 if success else 1)
