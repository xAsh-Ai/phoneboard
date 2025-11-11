"""
Laixi Device Mapper Tool
Interactive utility to help map ADB device IDs to Laixi device numbers

This tool:
1. Scans ADB devices (gets device IDs)
2. Sends Toast messages via Laixi WebSocket to help identify device numbers
3. Generates the mapping file for PhoneBoard GUI
"""

import asyncio
import websockets
import json
import subprocess
from pathlib import Path
from typing import List, Dict
import sys
import io

# Fix console encoding
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

LAIXI_WS_URL = "ws://127.0.0.1:22221"
MAPPING_FILE = Path("config/laixi_device_mapping.json")


def get_adb_devices() -> List[str]:
    """Get list of connected ADB device IDs"""
    try:
        result = subprocess.run(
            ["adb", "devices"],
            capture_output=True,
            text=True,
            timeout=5
        )

        devices = []
        for line in result.stdout.split('\n')[1:]:  # Skip header
            if line.strip() and '\tdevice' in line:
                device_id = line.split('\t')[0].strip()
                devices.append(device_id)

        return devices
    except Exception as e:
        print(f"[ERROR] Failed to get ADB devices: {e}")
        return []


async def send_toast(device_id: str, message: str):
    """Send toast message to specific device via Laixi"""
    try:
        async with websockets.connect(LAIXI_WS_URL) as websocket:
            command = {
                "action": "Toast",
                "comm": {
                    "deviceIds": device_id,
                    "content": message
                }
            }

            await websocket.send(json.dumps(command, ensure_ascii=False))
            response = await asyncio.wait_for(websocket.recv(), timeout=3)
            return response
    except Exception as e:
        print(f"[ERROR] WebSocket error: {e}")
        return None


async def interactive_mapping():
    """Interactive device mapping process"""
    print("=" * 70)
    print("Laixi Device Mapper Tool")
    print("=" * 70)

    # Get ADB devices
    print("\n[1] Scanning ADB devices...")
    devices = get_adb_devices()

    if not devices:
        print("[ERROR] No ADB devices found!")
        print("Please connect your devices and ensure ADB is working.")
        return

    print(f"[OK] Found {len(devices)} ADB devices:")
    for i, dev in enumerate(devices, 1):
        print(f"  {i}. {dev}")

    # Check Laixi connection
    print("\n[2] Testing Laixi WebSocket connection...")
    test_response = await send_toast("all", "PhoneBoard Mapper - Starting...")

    if not test_response:
        print("[ERROR] Cannot connect to Laixi WebSocket!")
        print("Make sure:")
        print("  1. Laixi application is running")
        print("  2. WebSocket API is enabled")
        return

    print("[OK] Laixi WebSocket connected!")

    # Interactive mapping
    print("\n[3] Interactive Device Mapping")
    print("-" * 70)
    print("We will send a toast message to each device.")
    print("Please observe which device shows the message and enter its Laixi number.")
    print("-" * 70)

    mapping = {}

    for i, device_id in enumerate(devices, 1):
        print(f"\n[Device {i}/{len(devices)}] ADB ID: {device_id}")
        print(f"Sending toast to device...")

        message = f"이 기기의 번호를 확인하세요 (Device {i})"
        await send_toast(device_id, message)

        while True:
            try:
                laixi_number = input(f"  Enter Laixi device number for this device (1-{len(devices)}): ").strip()

                if not laixi_number.isdigit():
                    print("  [ERROR] Please enter a number!")
                    continue

                laixi_number = int(laixi_number)

                if laixi_number < 1 or laixi_number > len(devices):
                    print(f"  [ERROR] Number must be between 1 and {len(devices)}!")
                    continue

                # Check for duplicates
                if any(m.get('laixi_number') == laixi_number for m in mapping.values()):
                    print(f"  [ERROR] Number {laixi_number} already assigned!")
                    continue

                break
            except KeyboardInterrupt:
                print("\n[CANCELLED] Mapping cancelled by user")
                return

        # Optional: Get device name
        device_name = input(f"  Enter custom name (optional, press Enter to use '디바이스 {laixi_number}'): ").strip()

        if not device_name:
            device_name = f"디바이스 {laixi_number}"

        mapping[device_id] = {
            "laixi_number": laixi_number,
            "name": device_name,
            "group": ""
        }

        print(f"  [OK] Mapped: {device_id} -> Laixi #{laixi_number} ({device_name})")

    # Save mapping
    print("\n[4] Saving mapping file...")
    save_mapping(mapping)
    print(f"[OK] Mapping saved to: {MAPPING_FILE}")

    # Display summary
    print("\n" + "=" * 70)
    print("Mapping Summary:")
    print("=" * 70)
    for device_id, info in mapping.items():
        print(f"  Laixi #{info['laixi_number']:2d} - {info['name']}")
        print(f"             ADB: {device_id}")
    print("=" * 70)

    print("\n[SUCCESS] Mapping complete!")
    print("Restart PhoneBoard GUI to see the new device numbers.")


def save_mapping(mapping: Dict):
    """Save mapping to JSON file"""
    from datetime import datetime

    data = {
        "description": "Laixi 디바이스 번호 매핑 파일",
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "devices": mapping
    }

    MAPPING_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(MAPPING_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    print("\n[PhoneBoard] Laixi Device Mapper\n")

    try:
        asyncio.run(interactive_mapping())
    except KeyboardInterrupt:
        print("\n\n[STOPPED] Tool interrupted by user")
    except Exception as e:
        print(f"\n\n[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
