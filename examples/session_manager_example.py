"""
SessionManager Usage Examples

Practical examples showing how to use SessionManager for persistent YouTube authentication.

Run this script to see SessionManager in action:
    python examples/session_manager_example.py
"""

import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.youtube.session_manager import SessionManager, export_session_to_json


def setup_logging():
    """Configure logging for examples"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def example_1_basic_usage():
    """Example 1: Basic save and load"""
    print("\n" + "=" * 60)
    print("EXAMPLE 1: Basic Save and Load")
    print("=" * 60)

    manager = SessionManager()

    # Simulate cookies from browser
    test_cookies = [
        {
            "name": "SID",
            "value": "example_session_id_abc123xyz",
            "domain": ".youtube.com",
            "path": "/",
            "secure": True,
            "httpOnly": False
        },
        {
            "name": "__Secure-3PSID",
            "value": "example_secure_psid_def456",
            "domain": ".youtube.com",
            "path": "/",
            "secure": True,
            "httpOnly": True
        }
    ]

    device_id = "example_device_001"

    # Save
    print(f"\n1. Saving session for {device_id}...")
    success = manager.save_session(device_id, test_cookies)
    print(f"   Result: {'SUCCESS' if success else 'FAILED'}")

    # Load
    print(f"\n2. Loading session...")
    loaded = manager.load_session(device_id)
    if loaded:
        print(f"   Loaded {len(loaded)} cookies")
        print(f"   First cookie: {loaded[0]['name']} = {loaded[0]['value'][:20]}...")
    else:
        print(f"   FAILED to load")

    # Cleanup
    manager.delete_session(device_id)
    print(f"\n3. Cleanup complete\n")


def example_2_session_validation():
    """Example 2: Session validation workflow"""
    print("\n" + "=" * 60)
    print("EXAMPLE 2: Session Validation Workflow")
    print("=" * 60)

    manager = SessionManager()
    device_id = "validation_test_device"

    # Check if session exists
    print(f"\n1. Checking if session exists...")
    if manager.validate_session(device_id):
        print(f"   [OK] Valid session found")
    else:
        print(f"   [X] No valid session, need to login")

    # Simulate login and save
    print(f"\n2. Simulating login...")
    cookies = [
        {"name": "SID", "value": "new_session", "domain": ".youtube.com"}
    ]
    manager.save_session(device_id, cookies)
    print(f"   Session saved")

    # Validate again
    print(f"\n3. Re-validating...")
    if manager.validate_session(device_id):
        print(f"   [OK] Session is now valid")

    # Cleanup
    manager.delete_session(device_id)
    print(f"\n4. Cleanup complete\n")


def example_3_multi_device():
    """Example 3: Managing multiple device sessions"""
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Multi-Device Session Management")
    print("=" * 60)

    manager = SessionManager()
    devices = ["device_001", "device_002", "device_003"]

    # Save sessions for multiple devices
    print(f"\n1. Saving sessions for {len(devices)} devices...")
    for device_id in devices:
        cookies = [
            {
                "name": "SID",
                "value": f"{device_id}_session",
                "domain": ".youtube.com"
            }
        ]
        manager.save_session(device_id, cookies)
        print(f"   [OK] {device_id} saved")

    # List all sessions
    print(f"\n2. Listing all sessions...")
    sessions = manager.list_sessions()
    for device_id, info in sessions.items():
        status = "[OK] VALID" if info['is_valid'] else "[X] INVALID"
        print(f"   {device_id}: {status} ({info['file_size']} bytes)")

    # Cleanup
    print(f"\n3. Cleaning up...")
    for device_id in devices:
        manager.delete_session(device_id)
    print(f"   All sessions deleted\n")


def example_4_error_handling():
    """Example 4: Error handling and recovery"""
    print("\n" + "=" * 60)
    print("EXAMPLE 4: Error Handling and Recovery")
    print("=" * 60)

    manager = SessionManager()
    device_id = "error_test_device"

    # Try to load non-existent session
    print(f"\n1. Loading non-existent session...")
    cookies = manager.load_session(device_id)
    if cookies is None:
        print(f"   [OK] Correctly returned None for non-existent session")

    # Save and corrupt the file
    print(f"\n2. Simulating corrupted session...")
    manager.save_session(device_id, [{"name": "test", "value": "123", "domain": ".youtube.com"}])

    # Manually corrupt the file
    session_path = manager._get_session_path(device_id)
    with open(session_path, 'wb') as f:
        f.write(b"corrupted data")
    print(f"   Session file corrupted")

    # Try to load corrupted session
    print(f"\n3. Loading corrupted session...")
    cookies = manager.load_session(device_id)
    if cookies is None:
        print(f"   [OK] Correctly handled corrupted session")

    # Validate should fail
    print(f"\n4. Validating corrupted session...")
    is_valid = manager.validate_session(device_id)
    print(f"   Result: {'VALID' if is_valid else '[X] INVALID (as expected)'}")

    # Cleanup
    manager.delete_session(device_id)
    print(f"\n5. Cleanup complete\n")


def example_5_session_metadata():
    """Example 5: Working with session metadata"""
    print("\n" + "=" * 60)
    print("EXAMPLE 5: Session Metadata")
    print("=" * 60)

    manager = SessionManager()
    device_id = "metadata_test_device"

    # Save session
    print(f"\n1. Saving session...")
    cookies = [
        {"name": f"cookie_{i}", "value": f"value_{i}", "domain": ".youtube.com"}
        for i in range(5)
    ]
    manager.save_session(device_id, cookies)

    # Get metadata
    print(f"\n2. Retrieving metadata...")
    metadata = manager.get_session_metadata(device_id)
    if metadata:
        print(f"   Device ID: {metadata['device_id']}")
        print(f"   File Path: {metadata['file_path']}")
        print(f"   File Size: {metadata['file_size']} bytes")
        print(f"   Created: {metadata['created_at']}")
        print(f"   Modified: {metadata['modified_at']}")
        print(f"   Valid: {metadata['is_valid']}")

    # Cleanup
    manager.delete_session(device_id)
    print(f"\n3. Cleanup complete\n")


def example_6_cleanup_operations():
    """Example 6: Cleanup invalid sessions"""
    print("\n" + "=" * 60)
    print("EXAMPLE 6: Cleanup Operations")
    print("=" * 60)

    manager = SessionManager()

    # Create valid sessions
    print(f"\n1. Creating valid sessions...")
    for i in range(3):
        manager.save_session(
            f"valid_device_{i}",
            [{"name": "SID", "value": f"session_{i}", "domain": ".youtube.com"}]
        )
    print(f"   Created 3 valid sessions")

    # Create invalid sessions
    print(f"\n2. Creating invalid sessions...")
    for i in range(2):
        device_id = f"invalid_device_{i}"
        session_path = manager._get_session_path(device_id)
        with open(session_path, 'wb') as f:
            f.write(b"corrupted")
    print(f"   Created 2 invalid sessions")

    # List all
    print(f"\n3. Listing all sessions...")
    sessions = manager.list_sessions()
    valid_count = sum(1 for s in sessions.values() if s['is_valid'])
    invalid_count = sum(1 for s in sessions.values() if not s['is_valid'])
    print(f"   Valid: {valid_count}, Invalid: {invalid_count}")

    # Cleanup invalid
    print(f"\n4. Cleaning up invalid sessions...")
    deleted = manager.cleanup_invalid_sessions()
    print(f"   Deleted {deleted} invalid sessions")

    # List again
    print(f"\n5. Listing remaining sessions...")
    sessions = manager.list_sessions()
    print(f"   Remaining: {len(sessions)} (all valid)")

    # Final cleanup
    for device_id in sessions.keys():
        manager.delete_session(device_id)
    print(f"\n6. Final cleanup complete\n")


def example_7_integration_pattern():
    """Example 7: Integration with automation workflow"""
    print("\n" + "=" * 60)
    print("EXAMPLE 7: Integration Pattern (Simulated)")
    print("=" * 60)

    manager = SessionManager()

    def ensure_logged_in(device_id: str) -> bool:
        """Ensure device is logged in, using cached session if available"""
        print(f"\n[{device_id}] Checking authentication...")

        # Try to load existing session
        cookies = manager.load_session(device_id)

        if cookies:
            print(f"[{device_id}] [OK] Session found, restoring...")
            # In real code: restore cookies to browser
            print(f"[{device_id}] Session restored ({len(cookies)} cookies)")
            return True

        # Need fresh login
        print(f"[{device_id}] [X] No session, performing login...")
        # In real code: perform Google login
        new_cookies = [
            {"name": "SID", "value": "new_session", "domain": ".youtube.com"}
        ]
        manager.save_session(device_id, new_cookies)
        print(f"[{device_id}] [OK] Login complete, session saved")
        return True

    # Simulate workflow
    print(f"\n1. First run (no sessions):")
    for i in range(3):
        ensure_logged_in(f"device_00{i}")

    print(f"\n2. Second run (sessions exist):")
    for i in range(3):
        ensure_logged_in(f"device_00{i}")

    # Cleanup
    print(f"\n3. Cleanup:")
    for i in range(3):
        manager.delete_session(f"device_00{i}")
    print(f"   All sessions deleted\n")


def run_all_examples():
    """Run all examples"""
    setup_logging()

    print("\n" + "=" * 60)
    print("SessionManager Examples")
    print("=" * 60)
    print("\nThese examples demonstrate practical usage of SessionManager")
    print("for persistent YouTube authentication in PhoneBoard.\n")

    examples = [
        example_1_basic_usage,
        example_2_session_validation,
        example_3_multi_device,
        example_4_error_handling,
        example_5_session_metadata,
        example_6_cleanup_operations,
        example_7_integration_pattern
    ]

    for i, example in enumerate(examples, 1):
        try:
            example()
        except Exception as e:
            print(f"\n[X] Example {i} failed: {e}\n")

    print("=" * 60)
    print("All examples complete!")
    print("=" * 60)
    print("\nFor more details, see:")
    print("  - docs/guides/SESSION_MANAGER_GUIDE.md")
    print("  - tests/youtube/test_session_manager.py")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    run_all_examples()
