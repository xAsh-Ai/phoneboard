"""
Laixi-GUI Integration Test
Laixi API 연동 테스트 스크립트
"""

import sys
import io
from pathlib import Path

# Fix console encoding for Windows
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from laixi.laixi_api_client import create_laixi_client


def test_laixi_connection():
    """Laixi 서버 연결 테스트"""
    print("=" * 60)
    print("Laixi API Connection Test")
    print("=" * 60)

    # Laixi 클라이언트 생성
    print("\n1. Creating Laixi API client...")
    client = create_laixi_client(check_availability=False)

    if not client:
        print("   ✗ Failed to create client")
        return False

    print("   ✓ Client created")

    # 연결 확인
    print("\n2. Checking Laixi server availability...")
    if client.is_available():
        print("   ✓ Laixi server is available at http://localhost:8080")
    else:
        print("   ✗ Laixi server is NOT available")
        print("   → Make sure Laixi application is running")
        print("   → Check if API server is enabled in Laixi settings")
        return False

    # 디바이스 목록 조회
    print("\n3. Fetching device list...")
    devices = client.list_devices()

    if devices:
        print(f"   ✓ Found {len(devices)} devices")
        print("\n   Devices:")
        for device in devices:
            device_id = device.get("device_id", "Unknown")
            device_num = device.get("device_number", "?")
            device_name = device.get("name", "Unnamed")
            print(f"     • {device_name} (#{device_num}) - ID: {device_id[-4:]}")
    else:
        print("   ⚠ No devices found or API response empty")
        print("   → This is OK if no devices are connected to Laixi")

    # 개별 디바이스 정보 조회 테스트
    if devices:
        test_device = devices[0]
        test_device_id = test_device.get("device_id")

        print(f"\n4. Testing get_device_info() for device: {test_device_id[-4:]}...")
        device_info = client.get_device_info(test_device_id)

        if device_info:
            print("   ✓ Device info retrieved successfully")
            print(f"     - Number: {device_info.get('device_number')}")
            print(f"     - Name: {device_info.get('name')}")
            print(f"     - Group: {device_info.get('group_name', 'None')}")
        else:
            print("   ✗ Failed to get device info")

    print("\n" + "=" * 60)
    print("✓ All tests completed!")
    print("=" * 60)
    return True


def test_gui_integration():
    """GUI 통합 테스트 (간단 시뮬레이션)"""
    print("\n" + "=" * 60)
    print("GUI Integration Simulation")
    print("=" * 60)

    print("\nSimulating device numbering with Laixi vs Fallback:")
    print("-" * 60)

    # 시뮬레이션 데이터
    adb_devices = [
        "988919484344525849",
        "98891a424446354950",
        "988919484343474841"
    ]

    client = create_laixi_client(check_availability=False)

    print("\nScenario 1: Laixi Connected")
    print("-" * 40)
    if client and client.is_available():
        for idx, device_id in enumerate(adb_devices, 1):
            laixi_info = client.get_device_info(device_id)

            if laixi_info:
                device_num = laixi_info.get("device_number", idx)
                device_name = laixi_info.get("name", f"디바이스 {device_num}")
                source = "Laixi"
            else:
                device_num = idx
                device_name = f"디바이스 {device_num}"
                source = "Fallback"

            short_id = device_id[-4:]
            print(f"  {device_name} ({short_id}) - Number: {device_num} [{source}]")
    else:
        print("  Laixi not available - using fallback")

    print("\nScenario 2: Laixi Disconnected (Fallback)")
    print("-" * 40)
    for idx, device_id in enumerate(adb_devices, 1):
        device_num = idx
        device_name = f"디바이스 {device_num}"
        short_id = device_id[-4:]
        print(f"  {device_name} ({short_id}) - Number: {device_num} [Fallback]")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    print("\n[PhoneBoard] Laixi Integration Test\n")

    # Test 1: Laixi 연결 테스트
    success = test_laixi_connection()

    # Test 2: GUI 통합 시뮬레이션
    test_gui_integration()

    print("\n[*] Test completed!\n")

    if not success:
        print("[!] Note: Some tests failed because Laixi is not running.")
        print("    This is OK - the GUI will use fallback mode automatically.\n")
