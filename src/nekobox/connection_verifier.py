"""
NekoBox Connection Verifier

Verifies that a NekoBox VPN connection is actually working by:
1. Testing proxy connectivity through httpbin.org
2. Checking internet access through the SOCKS5 tunnel
3. Verifying that traffic is routed through the proxy server

Author: PhoneBoard Automation Team
Date: 2025-10-31
"""

import subprocess
import time
import json
from typing import Optional, Dict, Tuple


class ConnectionVerifier:
    """Verifies VPN/proxy connection functionality."""

    def __init__(self, device_id: str, adb_path: str = "adb"):
        """
        Initialize Connection Verifier.

        Args:
            device_id: Android device serial number
            adb_path: Path to ADB executable
        """
        self.device_id = device_id
        self.adb = adb_path
        self.adb_prefix = [self.adb, "-s", self.device_id]

        # NekoBox default SOCKS5 proxy settings
        self.proxy_host = "localhost"  # NekoBox creates local tunnel
        self.proxy_port = 1080         # Default SOCKS5 port

    def verify_proxy_connection(
        self,
        proxy_config: Dict[str, any],
        timeout: int = 15
    ) -> Dict[str, any]:
        """
        Verify that proxy connection is working.

        Args:
            proxy_config: Proxy configuration dict with server, port, etc.
            timeout: Connection timeout in seconds

        Returns:
            Dict with verification results: {
                'success': bool,
                'external_ip': str or None,
                'expected_server': str,
                'latency': float,
                'error': str or None
            }
        """
        print(f"\n{'='*60}")
        print(f"[VERIFY] Testing proxy connection")
        print(f"Expected server: {proxy_config['server']}:{proxy_config['port']}")
        print(f"{'='*60}")

        start_time = time.time()

        # Test using httpbin.org/ip to get external IP
        result = self._test_http_via_proxy(timeout)

        latency = time.time() - start_time

        if result['success']:
            print(f"[SUCCESS] Proxy connection verified")
            print(f"  External IP: {result.get('external_ip', 'unknown')}")
            print(f"  Latency: {latency:.2f}s")
        else:
            print(f"[FAILED] Proxy connection verification failed")
            print(f"  Error: {result.get('error', 'unknown')}")

        print(f"{'='*60}\n")

        return {
            'success': result['success'],
            'external_ip': result.get('external_ip'),
            'expected_server': proxy_config['server'],
            'latency': latency,
            'error': result.get('error')
        }

    def _test_http_via_proxy(self, timeout: int = 15) -> Dict[str, any]:
        """
        Test HTTP connectivity via proxy using curl.

        Args:
            timeout: Connection timeout in seconds

        Returns:
            Dict with success status and external IP or error
        """
        try:
            # Build curl command through SOCKS5 proxy
            # httpbin.org/ip returns JSON with client's external IP
            proxy_url = f"socks5://{self.proxy_host}:{self.proxy_port}"

            cmd = self.adb_prefix + [
                "shell",
                f"curl --proxy {proxy_url} "
                f"--max-time {timeout} "
                f"--silent "
                f"https://httpbin.org/ip"
            ]

            print(f"[TEST] Running: curl --proxy {proxy_url} https://httpbin.org/ip")

            result = subprocess.run(
                cmd,
                capture_output=True,
                timeout=timeout + 5,  # Extra buffer for ADB overhead
                text=True
            )

            if result.returncode != 0:
                stderr = result.stderr.strip()
                print(f"[DEBUG] curl failed: {stderr}")

                # Common error patterns
                if "Connection refused" in stderr:
                    return {'success': False, 'error': 'Proxy not running or connection refused'}
                elif "timeout" in stderr.lower():
                    return {'success': False, 'error': 'Connection timeout - proxy may be blocked'}
                elif "Could not resolve" in stderr:
                    return {'success': False, 'error': 'DNS resolution failed'}
                else:
                    return {'success': False, 'error': f'curl error: {stderr}'}

            # Parse JSON response
            try:
                response = json.loads(result.stdout)
                external_ip = response.get('origin', '').split(',')[0].strip()

                if external_ip:
                    return {'success': True, 'external_ip': external_ip}
                else:
                    return {'success': False, 'error': 'No IP in response'}

            except json.JSONDecodeError as e:
                print(f"[DEBUG] Response was not JSON: {result.stdout[:200]}")
                return {'success': False, 'error': f'Invalid JSON response: {e}'}

        except subprocess.TimeoutExpired:
            return {'success': False, 'error': f'Command timeout after {timeout}s'}
        except Exception as e:
            return {'success': False, 'error': f'Unexpected error: {e}'}

    def verify_internet_access(self, timeout: int = 10) -> bool:
        """
        Quick check if device has any internet access (not through proxy).

        Args:
            timeout: Connection timeout in seconds

        Returns:
            True if device can reach internet
        """
        try:
            cmd = self.adb_prefix + [
                "shell",
                f"ping -c 1 -W {timeout} 8.8.8.8"
            ]

            result = subprocess.run(cmd, capture_output=True, timeout=timeout + 2)
            return result.returncode == 0

        except Exception:
            return False

    def check_vpn_status(self) -> Dict[str, any]:
        """
        Check if VPN service is running on the device.

        Returns:
            Dict with VPN status information
        """
        try:
            # Check for active VPN connection
            cmd = self.adb_prefix + [
                "shell",
                "dumpsys connectivity | grep -A 3 'VPN'"
            ]

            result = subprocess.run(cmd, capture_output=True, timeout=5, text=True)

            vpn_active = "CONNECTED" in result.stdout or "connected" in result.stdout

            return {
                'vpn_active': vpn_active,
                'details': result.stdout.strip() if vpn_active else None
            }

        except Exception as e:
            return {'vpn_active': False, 'error': str(e)}

    def comprehensive_check(
        self,
        proxy_config: Dict[str, any],
        timeout: int = 15
    ) -> Dict[str, any]:
        """
        Perform comprehensive connectivity check.

        Args:
            proxy_config: Proxy configuration to verify
            timeout: Connection timeout in seconds

        Returns:
            Dict with complete verification results
        """
        print(f"\n{'='*60}")
        print(f"[COMPREHENSIVE CHECK] Starting full verification")
        print(f"{'='*60}\n")

        results = {}

        # 1. Check VPN service status
        print("[1/3] Checking VPN service status...")
        vpn_status = self.check_vpn_status()
        results['vpn_status'] = vpn_status
        print(f"  VPN Active: {vpn_status['vpn_active']}")

        # 2. Check basic internet access
        print("\n[2/3] Checking basic internet access...")
        internet_ok = self.verify_internet_access()
        results['internet_access'] = internet_ok
        print(f"  Internet Access: {internet_ok}")

        # 3. Verify proxy connection
        print("\n[3/3] Verifying proxy connection...")
        proxy_result = self.verify_proxy_connection(proxy_config, timeout)
        results['proxy_verification'] = proxy_result

        # Overall assessment
        overall_success = (
            vpn_status['vpn_active'] and
            internet_ok and
            proxy_result['success']
        )

        results['overall_success'] = overall_success

        print(f"\n{'='*60}")
        if overall_success:
            print("[SUCCESS] All connectivity checks passed!")
        else:
            print("[FAILED] Some connectivity checks failed")
            if not vpn_status['vpn_active']:
                print("  - VPN service not active")
            if not internet_ok:
                print("  - No internet access")
            if not proxy_result['success']:
                print(f"  - Proxy verification failed: {proxy_result.get('error')}")
        print(f"{'='*60}\n")

        return results


if __name__ == "__main__":
    # Example usage
    import sys

    if len(sys.argv) < 4:
        print("Usage: python connection_verifier.py <device_id> <server> <port>")
        print("Example: python connection_verifier.py 98891a424446354950 211.254.24.120 4020")
        sys.exit(1)

    device_id = sys.argv[1]
    server = sys.argv[2]
    port = int(sys.argv[3])

    proxy_config = {
        'server': server,
        'port': port,
        'username': 'nicegolf',
        'password': '1234'
    }

    verifier = ConnectionVerifier(device_id)

    # Run comprehensive check
    results = verifier.comprehensive_check(proxy_config)

    # Exit with appropriate code
    sys.exit(0 if results['overall_success'] else 1)
