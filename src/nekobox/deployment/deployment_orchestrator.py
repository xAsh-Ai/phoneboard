"""
NekoBox Deployment Orchestrator

Coordinates the complete deployment workflow:
1. Read proxy assignments from JSON
2. Create profiles on all devices
3. Connect VPNs on all devices
4. Verify connections
5. Report results

Supports both dry-run and production modes for safe testing.

Author: PhoneBoard Automation Team
Date: 2025-10-31
"""

import json
import time
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime

from src.nekobox.profile_creator import RobustNekoBoxAutomation
from src.nekobox.vpn_connector import VPNConnector
from src.nekobox.connection_verifier import ConnectionVerifier


@dataclass
class DeviceDeploymentResult:
    """Results for a single device deployment."""
    device_id: str
    server: str
    port: int
    profile_created: bool
    vpn_connected: bool
    connection_verified: bool
    external_ip: Optional[str] = None
    error: Optional[str] = None
    latency: Optional[float] = None
    duration: Optional[float] = None

    @property
    def success(self) -> bool:
        """Overall success status."""
        return self.profile_created and self.vpn_connected and self.connection_verified


class DeploymentOrchestrator:
    """Orchestrates NekoBox deployment across multiple devices."""

    def __init__(
        self,
        proxy_assignments_path: str = "proxy_assignments.json",
        adb_path: str = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe",
        dry_run: bool = False
    ):
        """
        Initialize Deployment Orchestrator.

        Args:
            proxy_assignments_path: Path to proxy assignments JSON
            adb_path: Path to ADB executable
            dry_run: If True, simulate deployment without actual changes
        """
        self.proxy_assignments_path = Path(proxy_assignments_path)
        self.adb_path = adb_path
        self.dry_run = dry_run

        self.proxy_assignments: Dict[str, dict] = {}
        self.results: List[DeviceDeploymentResult] = []

        # Load proxy assignments
        self._load_proxy_assignments()

    def _load_proxy_assignments(self):
        """Load proxy assignments from JSON file."""
        if not self.proxy_assignments_path.exists():
            raise FileNotFoundError(f"Proxy assignments not found: {self.proxy_assignments_path}")

        with open(self.proxy_assignments_path, 'r', encoding='utf-8') as f:
            self.proxy_assignments = json.load(f)

        print(f"[LOADED] {len(self.proxy_assignments)} proxy assignments")

    def deploy_single_device(
        self,
        device_id: str,
        config: Dict[str, any],
        index: int,
        total: int
    ) -> DeviceDeploymentResult:
        """
        Deploy NekoBox profile and connection to a single device.

        Args:
            device_id: Android device serial
            config: Proxy configuration dict
            index: Current device index (1-based)
            total: Total number of devices

        Returns:
            DeviceDeploymentResult with all status information
        """
        print(f"\n{'='*70}")
        print(f"[{index}/{total}] DEPLOYING TO DEVICE: {device_id}")
        print(f"Server: {config['server']}:{config['port']}")
        print(f"Mode: {'DRY RUN' if self.dry_run else 'PRODUCTION'}")
        print(f"{'='*70}\n")

        start_time = time.time()

        result = DeviceDeploymentResult(
            device_id=device_id,
            server=config['server'],
            port=config['port'],
            profile_created=False,
            vpn_connected=False,
            connection_verified=False
        )

        try:
            if self.dry_run:
                # Dry run mode - simulate without actual changes
                print("[DRY RUN] Simulating deployment...")
                time.sleep(2)  # Simulate work
                result.profile_created = True
                result.vpn_connected = True
                result.connection_verified = True
                result.external_ip = f"{config['server']} (simulated)"
                result.latency = 1.5
                print("[DRY RUN] [OK] Profile creation simulated")
                print("[DRY RUN] [OK] VPN connection simulated")
                print("[DRY RUN] [OK] Connection verification simulated")

            else:
                # Production mode - actual deployment
                # Phase 1: Create Profile
                print("\n[PHASE 1/3] Creating NekoBox profile...")
                automation = RobustNekoBoxAutomation(device_id)

                result.profile_created = automation.create_socks5_profile(
                    server=config['server'],
                    port=str(config['port']),
                    username=config.get('username', ''),
                    password=config.get('password', '')
                )

                if not result.profile_created:
                    result.error = "Profile creation failed"
                    return result

                print("[SUCCESS] Profile created")
                time.sleep(2)

                # Phase 2: Connect VPN
                print("\n[PHASE 2/3] Connecting to VPN...")
                connector = VPNConnector(device_id, self.adb_path)

                result.vpn_connected = connector.connect_profile(
                    server=config['server'],
                    port=config['port']
                )

                if not result.vpn_connected:
                    result.error = "VPN connection failed"
                    return result

                print("[SUCCESS] VPN connected")
                time.sleep(5)  # Wait for VPN to establish

                # Phase 3: Verify Connection
                print("\n[PHASE 3/3] Verifying connection...")
                verifier = ConnectionVerifier(device_id, self.adb_path)

                verification = verifier.comprehensive_check(config, timeout=20)

                result.connection_verified = verification['overall_success']
                result.external_ip = verification.get('proxy_verification', {}).get('external_ip')
                result.latency = verification.get('proxy_verification', {}).get('latency')

                if not result.connection_verified:
                    result.error = verification.get('proxy_verification', {}).get('error', 'Verification failed')
                    return result

                print("[SUCCESS] Connection verified")

        except Exception as e:
            result.error = str(e)
            print(f"\n[ERROR] Deployment failed: {e}")

        finally:
            result.duration = time.time() - start_time

        # Print summary
        print(f"\n{'='*70}")
        if result.success:
            print(f"[{index}/{total}] [SUCCESS] DEVICE {device_id}")
            print(f"  External IP: {result.external_ip}")
            print(f"  Latency: {result.latency:.2f}s" if result.latency else "")
        else:
            print(f"[{index}/{total}] [FAILED] DEVICE {device_id}")
            print(f"  Error: {result.error}")
        print(f"  Duration: {result.duration:.1f}s")
        print(f"{'='*70}\n")

        return result

    def deploy_all(
        self,
        device_ids: Optional[List[str]] = None,
        sequential: bool = True
    ) -> List[DeviceDeploymentResult]:
        """
        Deploy to all devices (or specified subset).

        Args:
            device_ids: Optional list of specific device IDs to deploy to.
                       If None, deploys to all devices in proxy_assignments.json
            sequential: If True, deploy one at a time. If False, parallel (not implemented yet)

        Returns:
            List of DeviceDeploymentResult for each device
        """
        # Determine which devices to deploy to
        if device_ids is None:
            device_ids = list(self.proxy_assignments.keys())

        total = len(device_ids)

        print(f"\n{'='*70}")
        print(f"NEKOBOX DEPLOYMENT ORCHESTRATOR")
        print(f"{'='*70}")
        print(f"Mode: {'DRY RUN (SIMULATION)' if self.dry_run else 'PRODUCTION (REAL)'}")
        print(f"Devices: {total}")
        print(f"Strategy: {'Sequential' if sequential else 'Parallel'}")
        print(f"{'='*70}\n")

        # Clear previous results
        self.results = []

        # Deploy to each device
        for i, device_id in enumerate(device_ids, 1):
            if device_id not in self.proxy_assignments:
                print(f"[WARNING] Device {device_id} not in proxy assignments - skipping")
                continue

            config = self.proxy_assignments[device_id]
            result = self.deploy_single_device(device_id, config, i, total)
            self.results.append(result)

        # Print final summary
        self._print_final_summary()

        return self.results

    def _print_final_summary(self):
        """Print final deployment summary."""
        total = len(self.results)
        successful = sum(1 for r in self.results if r.success)
        failed = total - successful

        print(f"\n{'='*70}")
        print(f"DEPLOYMENT SUMMARY")
        print(f"{'='*70}\n")

        print(f"Total Devices: {total}")
        print(f"Successful: {successful} ({successful/total*100:.1f}%)")
        print(f"Failed: {failed} ({failed/total*100:.1f}%)")

        if failed > 0:
            print(f"\nFailed Devices:")
            for result in self.results:
                if not result.success:
                    print(f"  - {result.device_id}: {result.error}")

        avg_duration = sum(r.duration or 0 for r in self.results) / total if total > 0 else 0
        print(f"\nAverage Duration: {avg_duration:.1f}s per device")

        if self.dry_run:
            print(f"\n[WARNING] DRY RUN MODE - No actual changes were made")

        print(f"\n{'='*70}\n")

    def save_report(self, output_path: str = "deployment_report.json"):
        """
        Save deployment report to JSON file.

        Args:
            output_path: Path to save report
        """
        report = {
            'timestamp': datetime.now().isoformat(),
            'mode': 'dry_run' if self.dry_run else 'production',
            'total_devices': len(self.results),
            'successful': sum(1 for r in self.results if r.success),
            'failed': sum(1 for r in self.results if not r.success),
            'results': [asdict(r) for r in self.results]
        }

        output_file = Path(output_path)
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"[SAVED] Deployment report: {output_file}")

    def get_success_rate(self) -> float:
        """Get overall success rate as percentage."""
        if not self.results:
            return 0.0
        successful = sum(1 for r in self.results if r.success)
        return (successful / len(self.results)) * 100


if __name__ == "__main__":
    import sys

    # Parse command line arguments
    dry_run = '--dry-run' in sys.argv or '-d' in sys.argv

    print("\n" + "="*70)
    print("NekoBox Deployment Orchestrator")
    print("="*70)
    print(f"Mode: {'DRY RUN' if dry_run else 'PRODUCTION'}")
    print("="*70 + "\n")

    # Create orchestrator
    orchestrator = DeploymentOrchestrator(dry_run=dry_run)

    # Deploy to all devices
    results = orchestrator.deploy_all()

    # Save report
    report_name = f"deployment_report_{'dryrun' if dry_run else 'production'}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    orchestrator.save_report(report_name)

    # Exit with appropriate code
    success_rate = orchestrator.get_success_rate()
    sys.exit(0 if success_rate == 100.0 else 1)
