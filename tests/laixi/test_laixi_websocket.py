"""
Laixi WebSocket API Connection Test
WebSocket을 통해 Laixi API 연결 테스트 및 디바이스 정보 조회
"""

import asyncio
import websockets
import json
import sys
import io

# Fix console encoding
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

LAIXI_WS_URL = "ws://127.0.0.1:22221"


async def send_command(url, command_dict):
    """Laixi WebSocket으로 명령 전송"""
    try:
        async with websockets.connect(url) as websocket:
            command_str = json.dumps(command_dict, ensure_ascii=False)
            print(f"[SEND] {command_str}")

            await websocket.send(command_str)

            # 응답 대기 (5초 타임아웃)
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=5)
                print(f"[RECV] {response}")
                return response
            except asyncio.TimeoutError:
                print("[TIMEOUT] No response within 5 seconds")
                return None

    except websockets.exceptions.WebSocketException as e:
        print(f"[ERROR] WebSocket error: {e}")
        return None
    except Exception as e:
        print(f"[ERROR] {e}")
        return None


async def test_connection():
    """Laixi WebSocket 연결 테스트"""
    print("=" * 70)
    print("Laixi WebSocket API Test")
    print(f"URL: {LAIXI_WS_URL}")
    print("=" * 70)

    # Test 1: Toast 메시지 (연결 확인)
    print("\n1. Testing connection with Toast message...")
    print("-" * 70)

    toast_cmd = {
        "action": "Toast",
        "comm": {
            "deviceIds": "all",
            "content": "PhoneBoard GUI Test - 연결 확인"
        }
    }

    response = await send_command(LAIXI_WS_URL, toast_cmd)

    if response:
        print("[SUCCESS] Laixi WebSocket is connected!")
    else:
        print("[FAILED] Could not connect to Laixi WebSocket")
        print("Make sure:")
        print("  1. Laixi application is running")
        print("  2. WebSocket API is enabled in Laixi settings")
        return

    # Test 2: ADB 명령 실행 (디바이스 목록)
    print("\n2. Testing ADB command - list devices...")
    print("-" * 70)

    adb_cmd = {
        "action": "ADB",
        "comm": {
            "deviceIds": "all",
            "command": "adb devices"
        }
    }

    response = await send_command(LAIXI_WS_URL, adb_cmd)

    # Test 3: 가능한 action 타입 탐색
    print("\n3. Trying to get device information...")
    print("-" * 70)

    # 다양한 명령 시도
    possible_commands = [
        {"action": "GetDeviceList", "comm": {}},
        {"action": "GetDevices", "comm": {}},
        {"action": "DeviceInfo", "comm": {"deviceIds": "all"}},
        {"action": "ListDevices", "comm": {}},
        {"action": "ADB", "comm": {"deviceIds": "all", "command": "adb devices -l"}},
    ]

    for cmd in possible_commands:
        print(f"\nTrying: {cmd['action']}")
        response = await send_command(LAIXI_WS_URL, cmd)
        if response and "error" not in response.lower():
            print("[INFO] This might be a valid command!")

    print("\n" + "=" * 70)
    print("Test completed!")
    print("=" * 70)


if __name__ == "__main__":
    print("\n[PhoneBoard] Laixi WebSocket API Test\n")

    try:
        asyncio.run(test_connection())
    except KeyboardInterrupt:
        print("\n\n[STOPPED] Test interrupted by user")
    except Exception as e:
        print(f"\n\n[ERROR] Unexpected error: {e}")
