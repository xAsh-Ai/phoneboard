"""
Test Auto-Confirm Handler
자동 확인 버튼 핸들러 테스트
"""

import sys
import time
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from utils.safe_confirm_handler import SafeConfirmHandler, safe_step_with_auto_confirm


def test_basic_confirm():
    """기본 확인 버튼 테스트"""
    device_id = "988b19394652323039"
    handler = SafeConfirmHandler(device_id)

    print("=" * 60)
    print("Test: Basic Auto-Confirm")
    print("=" * 60)

    # 현재 화면에 확인 버튼이 있는지 확인하고 클릭
    clicked = handler.auto_confirm_if_safe(verbose=True)

    if clicked:
        print("\n[SUCCESS] Confirm button was clicked!")
    else:
        print("\n[INFO] No confirm button found or not safe to click")


def test_confirm_loop():
    """여러 번 확인 버튼 누르기 테스트"""
    device_id = "988b19394652323039"
    handler = SafeConfirmHandler(device_id)

    print("\n" + "=" * 60)
    print("Test: Auto-Confirm Loop (up to 3 times)")
    print("=" * 60)

    count = handler.auto_confirm_loop(max_attempts=3, delay=1.0)

    print(f"\n[RESULT] Clicked confirm button {count} time(s)")


def test_safe_step_integration():
    """safe_step_with_auto_confirm 통합 테스트"""
    device_id = "988b19394652323039"
    adb_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

    print("\n" + "=" * 60)
    print("Test: Safe Step with Auto-Confirm Integration")
    print("=" * 60)

    def dummy_action():
        """더미 액션"""
        print("  [ACTION] Performing dummy action...")
        time.sleep(1)
        return True

    # safe_step 실행 (전후로 자동 확인 처리)
    result = safe_step_with_auto_confirm(
        "Test Action",
        dummy_action,
        device_id,
        adb_path
    )

    print(f"\n[RESULT] Step completed: {result}")


def test_nekobox_workflow_with_auto_confirm():
    """NekoBox 워크플로우에 자동 확인 통합"""
    device_id = "988b19394652323039"
    adb_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

    print("\n" + "=" * 60)
    print("Test: NekoBox Profile Creation with Auto-Confirm")
    print("=" * 60)

    import subprocess

    # 헬퍼 함수들
    def launch_nekobox():
        print("  [ACTION] Launching NekoBox...")
        subprocess.run([adb_path, '-s', device_id, 'shell',
                       'am', 'start', '-n', 'moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity'])
        time.sleep(3)
        return True

    def tap_menu():
        print("  [ACTION] Tapping menu button...")
        subprocess.run([adb_path, '-s', device_id, 'shell', 'input', 'tap', '1010', '182'])
        time.sleep(1.5)
        return True

    # 각 단계를 auto-confirm과 함께 실행
    try:
        safe_step_with_auto_confirm("Launch NekoBox", launch_nekobox, device_id, adb_path)
        safe_step_with_auto_confirm("Open Menu", tap_menu, device_id, adb_path)

        print("\n[SUCCESS] Workflow completed with auto-confirm!")

    except Exception as e:
        print(f"\n[ERROR] Workflow failed: {e}")


def main():
    """메인 테스트 함수"""
    print("\n")
    print("=" * 60)
    print("     Auto-Confirm Handler Test Suite")
    print("=" * 60)

    tests = [
        ("Basic Confirm", test_basic_confirm),
        ("Confirm Loop", test_confirm_loop),
        ("Safe Step Integration", test_safe_step_integration),
        ("NekoBox Workflow", test_nekobox_workflow_with_auto_confirm),
    ]

    print("\nAvailable tests:")
    for i, (name, _) in enumerate(tests, 1):
        print(f"  {i}. {name}")
    print(f"  {len(tests) + 1}. Run all tests")

    choice = input("\nSelect test to run (1-5): ").strip()

    if choice == str(len(tests) + 1):
        # Run all
        for name, test_func in tests:
            test_func()
            time.sleep(2)
    elif choice.isdigit() and 1 <= int(choice) <= len(tests):
        # Run selected
        _, test_func = tests[int(choice) - 1]
        test_func()
    else:
        print("Invalid choice!")


if __name__ == "__main__":
    main()
