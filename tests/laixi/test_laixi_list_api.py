"""
Test Laixi List API to get all device information
This should return device IDs, names, and numbers automatically!
"""

import asyncio
import websockets
import json

LAIXI_WS_URL = "ws://127.0.0.1:22221"


async def test_list_api():
    """Test the List API to get all device information"""
    print("=" * 70)
    print("Testing Laixi List API")
    print("=" * 70)

    try:
        print(f"\n[1] Connecting to Laixi WebSocket at {LAIXI_WS_URL}...")
        async with websockets.connect(LAIXI_WS_URL) as websocket:
            print("[OK] Connected!")

            # Send List command
            print("\n[2] Sending List command...")
            command = {"action": "List"}

            await websocket.send(json.dumps(command))
            print(f"[SENT] {json.dumps(command)}")

            # Wait for response
            print("\n[3] Waiting for response...")
            response = await asyncio.wait_for(websocket.recv(), timeout=5)

            print("[RECEIVED] Raw response:")
            print(response)

            # Parse JSON response
            print("\n[4] Parsing response...")
            data = json.loads(response)

            print("\n" + "=" * 70)
            print("Device Information:")
            print("=" * 70)
            print(json.dumps(data, indent=2, ensure_ascii=False))

            # Try to extract device list if it exists
            if isinstance(data, dict):
                print("\n[5] Analyzing response structure...")
                print(f"Response keys: {list(data.keys())}")

                # Look for device list in various possible keys
                possible_keys = ['devices', 'deviceList', 'data', 'result', 'list', 'comm']
                for key in possible_keys:
                    if key in data:
                        print(f"\n[FOUND] Device data in key '{key}':")
                        print(json.dumps(data[key], indent=2, ensure_ascii=False))

                # Check if data is the StatusCode format from Toast
                if 'StatusCode' in data:
                    print(f"\nStatus Code: {data['StatusCode']}")
                    if 'Data' in data:
                        print(f"Data: {data['Data']}")

                        # The Data field might contain device list
                        if isinstance(data['Data'], list):
                            print(f"\n[SUCCESS] Found {len(data['Data'])} devices!")
                            for i, device_id in enumerate(data['Data'], 1):
                                print(f"  Device {i}: {device_id}")

            print("\n" + "=" * 70)

    except asyncio.TimeoutError:
        print("[ERROR] Timeout waiting for response")
    except websockets.exceptions.WebSocketException as e:
        print(f"[ERROR] WebSocket error: {e}")
    except json.JSONDecodeError as e:
        print(f"[ERROR] Failed to parse JSON: {e}")
    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_list_api())
