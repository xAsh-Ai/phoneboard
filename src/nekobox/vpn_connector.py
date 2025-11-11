"""
NekoBox VPN Connection Manager

Activates NekoBox profiles after creation by:
1. Finding the profile in the RecyclerView by server:port
2. Tapping the floating action button (FAB) to connect
3. Verifying connection status

Author: PhoneBoard Automation Team
Date: 2025-10-31
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from typing import Optional, Tuple, Dict
from src.utils.safe_confirm_handler import SafeConfirmHandler


class VPNConnector:
    """Manages VPN connection activation for NekoBox profiles."""

    def __init__(self, device_id: str, adb_path: str = "adb"):
        """
        Initialize VPN Connector.

        Args:
            device_id: Android device serial number
            adb_path: Path to ADB executable
        """
        self.device_id = device_id
        self.adb = adb_path
        self.adb_prefix = [self.adb, "-s", self.device_id]

        # Initialize confirm handler for VPN permission dialogs
        self.confirm_handler = SafeConfirmHandler(device_id, adb_path)

    def get_ui_tree(self) -> Optional[ET.Element]:
        """
        Dump and parse UI hierarchy.

        Returns:
            Parsed XML tree root or None if failed
        """
        try:
            # Dump UI hierarchy
            dump_cmd = self.adb_prefix + ["shell", "uiautomator", "dump", "/sdcard/window_dump.xml"]
            subprocess.run(dump_cmd, capture_output=True, timeout=10)

            # Pull XML file (as bytes to avoid encoding issues)
            pull_cmd = self.adb_prefix + ["shell", "cat", "/sdcard/window_dump.xml"]
            result = subprocess.run(pull_cmd, capture_output=True, timeout=10)

            if result.returncode != 0 or not result.stdout:
                return None

            # Parse XML from bytes (UTF-8)
            xml_content = result.stdout.decode('utf-8', errors='ignore')
            return ET.fromstring(xml_content)
        except Exception as e:
            print(f"[ERROR] Failed to get UI tree: {e}")
            return None

    def find_profile_by_name(self, server: str, port: int) -> Optional[Dict[str, any]]:
        """
        Find a profile card in the RecyclerView by server:port.

        Args:
            server: Proxy server IP
            port: Proxy port number

        Returns:
            Dict with profile info and bounds, or None if not found
        """
        ui_tree = self.get_ui_tree()
        if ui_tree is None:
            return None

        profile_name = f"{server}:{port}"
        print(f"[SEARCH] Looking for profile: {profile_name}")

        # Find all profile name TextViews
        for elem in ui_tree.iter():
            resource_id = elem.get('resource-id', '')
            text = elem.get('text', '')

            if resource_id == 'moe.nb4a:id/profile_name' and text == profile_name:
                # Found the profile! Get parent CardView bounds
                parent = self._find_parent_cardview(ui_tree, elem)
                if parent is not None:
                    bounds = parent.get('bounds', '')
                    print(f"[FOUND] Profile '{profile_name}' at bounds: {bounds}")
                    return {
                        'name': profile_name,
                        'bounds': bounds,
                        'element': parent
                    }

        print(f"[NOT FOUND] Profile '{profile_name}' not in UI")
        return None

    def _find_parent_cardview(self, tree: ET.Element, target: ET.Element) -> Optional[ET.Element]:
        """
        Find parent CardView of a given element.

        Args:
            tree: Full UI tree root
            target: Target element to find parent for

        Returns:
            Parent CardView element or None
        """
        # Build parent map
        parent_map = {c: p for p in tree.iter() for c in p}

        # Traverse up to find CardView
        current = target
        for _ in range(10):  # Max depth
            if current not in parent_map:
                break
            current = parent_map[current]
            if current.get('class') == 'androidx.cardview.widget.CardView':
                return current

        return None

    def extract_center_from_bounds(self, bounds_str: str) -> Optional[Tuple[int, int]]:
        """
        Extract center coordinates from bounds string.

        Args:
            bounds_str: Bounds in format "[x1,y1][x2,y2]"

        Returns:
            (x, y) center coordinates or None
        """
        try:
            # Parse: "[x1,y1][x2,y2]"
            parts = bounds_str.replace('][', ',').replace('[', '').replace(']', '').split(',')
            x1, y1, x2, y2 = map(int, parts)

            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2

            return (center_x, center_y)
        except Exception as e:
            print(f"[ERROR] Failed to parse bounds '{bounds_str}': {e}")
            return None

    def tap_coordinates(self, x: int, y: int) -> bool:
        """
        Tap at specific screen coordinates.

        Args:
            x: X coordinate
            y: Y coordinate

        Returns:
            True if tap succeeded
        """
        try:
            cmd = self.adb_prefix + ["shell", "input", "tap", str(x), str(y)]
            result = subprocess.run(cmd, capture_output=True, timeout=5)
            return result.returncode == 0
        except Exception as e:
            print(f"[ERROR] Tap failed at ({x}, {y}): {e}")
            return False

    def find_and_tap_fab(self) -> bool:
        """
        Find and tap the floating action button (Connect button).

        Returns:
            True if FAB was tapped successfully
        """
        ui_tree = self.get_ui_tree()
        if ui_tree is None:
            return False

        # Find FAB with resource-id="moe.nb4a:id/fab"
        for elem in ui_tree.iter():
            resource_id = elem.get('resource-id', '')
            content_desc = elem.get('content-desc', '')

            if resource_id == 'moe.nb4a:id/fab' and content_desc == 'Connect':
                bounds = elem.get('bounds', '')
                coords = self.extract_center_from_bounds(bounds)

                if coords:
                    x, y = coords
                    print(f"[FAB] Tapping Connect button at ({x}, {y})")
                    return self.tap_coordinates(x, y)

        print("[ERROR] Connect FAB not found")
        return False

    def select_profile(self, server: str, port: int) -> bool:
        """
        Select a profile by tapping it (makes it the active profile).

        Args:
            server: Proxy server IP
            port: Proxy port number

        Returns:
            True if profile was selected
        """
        profile = self.find_profile_by_name(server, port)
        if profile is None:
            return False

        # Tap the profile card to select it
        coords = self.extract_center_from_bounds(profile['bounds'])
        if coords is None:
            return False

        x, y = coords
        print(f"[SELECT] Tapping profile at ({x}, {y})")
        return self.tap_coordinates(x, y)

    def connect_profile(self, server: str, port: int, verify_delay: float = 2.0) -> bool:
        """
        Connect to a VPN profile by server:port.

        Workflow:
        1. Find profile in RecyclerView
        2. Tap profile to select it
        3. Wait briefly
        4. Tap FAB to connect

        Args:
            server: Proxy server IP
            port: Proxy port number
            verify_delay: Seconds to wait between selection and connection

        Returns:
            True if connection was initiated successfully
        """
        print(f"\n{'='*60}")
        print(f"[VPN CONNECT] Initiating connection to {server}:{port}")
        print(f"{'='*60}")

        # Step 1: Find and select the profile
        if not self.select_profile(server, port):
            print("[FAILED] Could not select profile")
            return False

        print("[SUCCESS] Profile selected")

        # Step 2: Wait for UI to update
        print(f"[WAIT] Waiting {verify_delay}s for UI to stabilize...")
        time.sleep(verify_delay)

        # Step 3: Tap FAB to connect
        if not self.find_and_tap_fab():
            print("[FAILED] Could not tap Connect button")
            return False

        print("[SUCCESS] Connect button tapped")

        # Step 4: Handle VPN permission dialog (if it appears)
        print("[WAIT] Checking for VPN permission dialog...")
        time.sleep(1.0)  # Give dialog time to appear

        # Auto-confirm VPN permission (안전하게 확인 버튼 누름)
        clicked = self.confirm_handler.auto_confirm_loop(max_attempts=3, delay=0.5)

        if clicked > 0:
            print(f"[SUCCESS] Handled {clicked} confirmation dialog(s)")
        else:
            print("[INFO] No confirmation dialogs found (already approved or not needed)")

        print(f"{'='*60}\n")

        return True

    def disconnect(self) -> bool:
        """
        Disconnect from VPN by tapping the FAB (which becomes 'Disconnect' when connected).

        Returns:
            True if disconnect was initiated
        """
        print("\n[VPN DISCONNECT] Initiating disconnection...")

        # The FAB changes to "Disconnect" when VPN is connected
        # We can just tap it again to disconnect
        result = self.find_and_tap_fab()

        if result:
            print("[SUCCESS] Disconnect button tapped")
        else:
            print("[FAILED] Could not tap Disconnect button")

        return result

    def get_connection_status(self) -> Dict[str, any]:
        """
        Check VPN connection status by examining UI state.

        Returns:
            Dict with status info: {
                'connected': bool,
                'profile_name': str or None,
                'fab_state': str ('Connect' or 'Disconnect')
            }
        """
        ui_tree = self.get_ui_tree()
        if ui_tree is None:
            return {
                'connected': False,
                'profile_name': None,
                'fab_state': 'unknown',
                'error': 'Failed to get UI tree'
            }

        # Find FAB to check its state
        fab_state = None
        for elem in ui_tree.iter():
            resource_id = elem.get('resource-id', '')
            if resource_id == 'moe.nb4a:id/fab':
                fab_state = elem.get('content-desc', '')
                break

        # Find selected profile (has selected_view indicator)
        selected_profile = None
        for elem in ui_tree.iter():
            resource_id = elem.get('resource-id', '')
            if resource_id == 'moe.nb4a:id/selected_view':
                # This is the selection indicator, find profile_name in same card
                parent = self._find_parent_cardview(ui_tree, elem)
                if parent:
                    for child in parent.iter():
                        if child.get('resource-id') == 'moe.nb4a:id/profile_name':
                            selected_profile = child.get('text', '')
                            break
                break

        # Determine connection status
        # When connected, FAB says "Disconnect" or shows pause icon
        # When disconnected, FAB says "Connect" or shows play icon
        connected = fab_state not in ['Connect', None]

        return {
            'connected': connected,
            'profile_name': selected_profile,
            'fab_state': fab_state or 'unknown'
        }


if __name__ == "__main__":
    # Example usage
    import sys

    if len(sys.argv) < 4:
        print("Usage: python vpn_connector.py <device_id> <server> <port>")
        print("Example: python vpn_connector.py 98891a424446354950 211.254.24.120 4020")
        sys.exit(1)

    device_id = sys.argv[1]
    server = sys.argv[2]
    port = int(sys.argv[3])

    connector = VPNConnector(device_id)

    # Check status before
    print("\n=== Before Connection ===")
    status = connector.get_connection_status()
    print(f"Connected: {status['connected']}")
    print(f"Profile: {status['profile_name']}")
    print(f"FAB State: {status['fab_state']}")

    # Connect
    success = connector.connect_profile(server, port)

    if success:
        # Wait for connection to establish
        time.sleep(3)

        # Check status after
        print("\n=== After Connection ===")
        status = connector.get_connection_status()
        print(f"Connected: {status['connected']}")
        print(f"Profile: {status['profile_name']}")
        print(f"FAB State: {status['fab_state']}")
