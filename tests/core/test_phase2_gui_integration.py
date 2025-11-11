"""
Phase 2 GUI Integration Test
Tests the complete GUI workflow with real file loading
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

def test_gui_manual():
    """
    Manual GUI test instructions

    This test opens the actual GUI for manual testing.
    Follow the instructions below to verify Phase 2 integration.
    """
    print("\n" + "=" * 60)
    print("PHASE 2 GUI INTEGRATION TEST")
    print("=" * 60)
    print("\nThis will launch the PhoneBoard GUI for manual testing.")
    print("\nTEST STEPS:")
    print("-" * 60)
    print("1. GUI will open automatically")
    print("2. Navigate to Tab 2: '📋 작업 관리'")
    print("3. Click '파일 선택' button")
    print("4. Select: 01_input/sample_tasks.csv")
    print("5. Click '유효성 검증' button")
    print("6. Verify SUCCESS toast message appears")
    print("7. Verify task table populates with 5 tasks")
    print("8. Check that video IDs are correctly extracted")
    print("-" * 60)
    print("\nEXPECTED RESULTS:")
    print("✓ File path displays in label")
    print("✓ Green success toast: '✓ 유효성 검사 통과: 5개 작업'")
    print("✓ Task table shows 5 rows")
    print("✓ Video IDs are extracted (e.g., dQw4w9WgXcQ)")
    print("✓ Start button becomes enabled")
    print("-" * 60)

    print("\nPress Enter to launch GUI...")
    input()

    # Launch GUI
    import run_gui

    print("\n" + "=" * 60)
    print("GUI TEST COMPLETED")
    print("=" * 60)
    print("\nDid all tests pass? (Check the steps above)")

def test_invalid_file():
    """
    Test with invalid file to verify error handling
    """
    print("\n" + "=" * 60)
    print("INVALID FILE TEST - Error Handling Verification")
    print("=" * 60)

    # Create an invalid test file
    invalid_file = Path("01_input/invalid_test.csv")
    with open(invalid_file, 'w', encoding='utf-8') as f:
        f.write("wrong,columns,here\n")
        f.write("data1,data2,data3\n")

    print(f"\n✓ Created invalid test file: {invalid_file}")
    print("\nTEST STEPS:")
    print("-" * 60)
    print("1. In the GUI, click '파일 선택'")
    print("2. Select: 01_input/invalid_test.csv")
    print("3. Click '유효성 검증'")
    print("4. Verify ERROR dialog appears")
    print("5. Dialog should show missing required columns")
    print("-" * 60)
    print("\nEXPECTED ERROR MESSAGE:")
    print("'필수 컬럼 누락: videoUrl, accountId, comment, replyMode, note'")
    print("-" * 60)

    print("\nInvalid file created. Run manual GUI test to verify.")

    # Cleanup
    if invalid_file.exists():
        print(f"\nCleanup: Remove {invalid_file} after testing")

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("PHASE 2 GUI INTEGRATION TEST SUITE")
    print("=" * 60)
    print("\nSelect test:")
    print("1. Valid file test (manual GUI)")
    print("2. Invalid file test (error handling)")
    print("3. Both tests")

    choice = input("\nEnter choice (1-3): ").strip()

    if choice == "1":
        test_gui_manual()
    elif choice == "2":
        test_invalid_file()
    elif choice == "3":
        test_invalid_file()
        print("\n" + "=" * 60)
        print("Now launching GUI for valid file test...")
        print("=" * 60)
        test_gui_manual()
    else:
        print("Invalid choice. Exiting.")
        sys.exit(1)
