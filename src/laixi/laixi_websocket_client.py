"""
Laixi WebSocket Client
Automatic device information retrieval via WebSocket API
"""

import asyncio
import websockets
import json
from typing import List, Dict, Optional
from pathlib import Path


class LaixiWebSocketClient:
    """Client for Laixi WebSocket API"""

    def __init__(self, ws_url: str = "ws://127.0.0.1:22221"):
        self.ws_url = ws_url
        self.timeout = 5.0

    async def _send_command(self, command: Dict) -> Optional[Dict]:
        """Send command to Laixi WebSocket and get response"""
        try:
            async with websockets.connect(self.ws_url) as websocket:
                # Send command
                await websocket.send(json.dumps(command, ensure_ascii=False))

                # Wait for response
                response = await asyncio.wait_for(
                    websocket.recv(),
                    timeout=self.timeout
                )

                # Parse response
                return json.loads(response)

        except asyncio.TimeoutError:
            print(f"[ERROR] Timeout waiting for Laixi response")
            return None
        except websockets.exceptions.WebSocketException as e:
            print(f"[ERROR] WebSocket error: {e}")
            return None
        except Exception as e:
            print(f"[ERROR] Unexpected error: {e}")
            return None

    async def get_all_devices(self) -> List[Dict]:
        """
        Get all connected devices with their information

        Returns:
            List of device dictionaries with keys:
            - deviceId: ADB device ID
            - no: Laixi device number
            - name: Device name
            - isOtg: Whether device is OTG connected
            - isCloud: Whether device is cloud phone
            - groupIds: Group IDs (if any)
        """
        command = {"action": "List"}
        response = await self._send_command(command)

        if not response:
            return []

        # Check status code
        if response.get("StatusCode") != 200:
            print(f"[ERROR] Laixi returned status code: {response.get('StatusCode')}")
            return []

        # Parse the result field (it's a JSON string)
        result_str = response.get("result", "[]")
        try:
            devices = json.loads(result_str)
            return devices if isinstance(devices, list) else []
        except json.JSONDecodeError as e:
            print(f"[ERROR] Failed to parse device list: {e}")
            return []

    async def get_device_info(self, device_id: str) -> Optional[Dict]:
        """
        Get information for a specific device

        Args:
            device_id: ADB device ID

        Returns:
            Device info dict or None if not found
        """
        devices = await self.get_all_devices()

        for device in devices:
            if device.get("deviceId") == device_id:
                return device

        return None

    async def send_toast(self, device_ids: str, message: str) -> bool:
        """
        Send toast message to devices

        Args:
            device_ids: "all" or specific device ID
            message: Message to display

        Returns:
            True if successful
        """
        command = {
            "action": "Toast",
            "comm": {
                "deviceIds": device_ids,
                "content": message
            }
        }

        response = await self._send_command(command)
        return response is not None and response.get("StatusCode") == 200

    def get_all_devices_sync(self) -> List[Dict]:
        """Synchronous version of get_all_devices"""
        return asyncio.run(self.get_all_devices())

    def get_device_info_sync(self, device_id: str) -> Optional[Dict]:
        """Synchronous version of get_device_info"""
        return asyncio.run(self.get_device_info(device_id))


def create_laixi_websocket_client(ws_url: str = "ws://127.0.0.1:22221") -> LaixiWebSocketClient:
    """
    Factory function to create Laixi WebSocket client

    Args:
        ws_url: WebSocket URL (default: ws://127.0.0.1:22221)

    Returns:
        LaixiWebSocketClient instance
    """
    return LaixiWebSocketClient(ws_url)


async def test_connection():
    """Test WebSocket connection and device retrieval"""
    client = create_laixi_websocket_client()

    print("Testing Laixi WebSocket connection...")
    devices = await client.get_all_devices()

    if devices:
        print(f"\n[SUCCESS] Found {len(devices)} devices:")
        for device in devices:
            print(f"  Laixi #{device['no']:2d} - {device['name']}")
            print(f"             ID: {device['deviceId']}")
    else:
        print("\n[FAILED] Could not retrieve devices")


if __name__ == "__main__":
    asyncio.run(test_connection())
