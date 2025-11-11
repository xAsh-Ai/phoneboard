"""
Production deployment test on a single device.

Complete workflow:
1. Read IP assignment from proxy_assignments.json
2. Create NekoBox SOCKS5 profile
3. Connect VPN (auto-approve permission dialog)
4. Verify connection

Device: 98891a424446354950 (for testing)
"""

import json
from src.nekobox.deployment.deployment_orchestrator import DeploymentOrchestrator

# Test on single device first
TEST_DEVICE = "98891a424446354950"

def main():
    print("\n" + "="*70)
    print("PRODUCTION DEPLOYMENT - SINGLE DEVICE TEST")
    print("="*70)
    print(f"Device: {TEST_DEVICE}")
    print("Mode: PRODUCTION (REAL)")
    print("="*70 + "\n")

    # Create orchestrator in PRODUCTION mode (dry_run=False)
    orchestrator = DeploymentOrchestrator(dry_run=False)

    # Deploy to single device
    results = orchestrator.deploy_all(device_ids=[TEST_DEVICE])

    # Save report
    orchestrator.save_report("deployment_report_single_production.json")

    # Check result
    if results and results[0].success:
        print("\n" + "="*70)
        print("[SUCCESS] Single device deployment completed!")
        print("="*70)
        print(f"External IP: {results[0].external_ip}")
        print(f"Expected Server: {results[0].server}")
        print(f"Latency: {results[0].latency:.2f}s")
        print(f"Duration: {results[0].duration:.1f}s")
        print("="*70 + "\n")
        return True
    else:
        print("\n" + "="*70)
        print("[FAILED] Single device deployment failed!")
        print("="*70)
        if results:
            print(f"Error: {results[0].error}")
        print("="*70 + "\n")
        return False


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
