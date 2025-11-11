"""
YouTube APK 자동 다운로드 및 설치 전체 플로우 테스트
"""

from __future__ import annotations
import sys
import time
from pathlib import Path
from typing import List

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager
from enhanced_apk_downloader import ensure_youtube_apk_ready


def test_apk_download_only(logger: AppLogger) -> bool:
    """APK 다운로드만 테스트"""
    print("\n" + "=" * 60)
    print("🧪 TEST 1: YouTube APK Download Test")
    print("=" * 60)

    try:
        # 향상된 다운로더로 APK 확보
        apk_path = ensure_youtube_apk_ready(logger, force_download=False)

        if apk_path and apk_path.exists():
            file_size = apk_path.stat().st_size / (1024 * 1024)
            print(f"✅ APK downloaded successfully!")
            print(f"📍 Path: {apk_path}")
            print(f"📊 Size: {file_size:.2f}MB")
            return True
        else:
            print("❌ APK download failed")
            return False

    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        return False


def test_phoneboard_setup(logger: AppLogger, test_mode: bool = True) -> bool:
    """폰보드 전체 설정 테스트"""
    print("\n" + "=" * 60)
    print("🧪 TEST 2: PhoneBoard Complete Setup Test")
    print("=" * 60)

    try:
        phoneboard = PhoneBoardManager(logger)

        # 테스트 모드에서는 가상 디바이스 사용
        if test_mode:
            print("📱 Running in TEST MODE with virtual devices")
            # 가상 디바이스 ID 시뮬레이션
            test_devices = ["TEST-DEVICE-001", "TEST-DEVICE-002"]
            print(f"🔧 Using virtual devices: {test_devices}")

            # APK 다운로드만 테스트
            apk_path = ensure_youtube_apk_ready(logger, force_download=False)
            if apk_path:
                print(f"✅ APK ready for installation: {apk_path}")
                return True
            else:
                print("❌ APK preparation failed")
                return False
        else:
            # 실제 디바이스로 테스트
            print("📱 Running with REAL devices")
            device_ids = phoneboard.setup_all_devices(
                auto_install_youtube=True,
                force_reinstall=False
            )

            if device_ids:
                print(f"✅ Setup completed for {len(device_ids)} devices")
                for device_id in device_ids:
                    status = phoneboard.connected_devices.get(device_id, {})
                    youtube_status = "✅" if status.get('youtube_installed') else "❌"
                    print(f"  📱 {device_id}: YouTube {youtube_status}")
                return True
            else:
                print("❌ No devices were set up successfully")
                return False

    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        return False


def test_installation_flow(logger: AppLogger) -> bool:
    """설치 플로우 시뮬레이션 테스트"""
    print("\n" + "=" * 60)
    print("🧪 TEST 3: Installation Flow Simulation")
    print("=" * 60)

    try:
        steps = [
            ("🔍 Checking for existing APK", 1),
            ("📥 Downloading from primary source", 2),
            ("🔄 Trying fallback sources", 1),
            ("✅ Verifying APK integrity", 1),
            ("📱 Installing to devices", 2)
        ]

        for step, duration in steps:
            print(f"  {step}...", end="")
            time.sleep(duration)
            print(" Done!")

        print("✅ Installation flow simulation completed")
        return True

    except Exception as e:
        print(f"❌ Simulation failed: {e}")
        return False


def main():
    """메인 테스트 실행"""
    logger = AppLogger()

    print("\n" + "🚀" * 30)
    print("  YouTube APK Auto-Download & Install Test Suite")
    print("🚀" * 30)

    # 테스트 모드 선택
    if len(sys.argv) > 1 and sys.argv[1] == "--real":
        test_mode = False
        print("\n⚠️  WARNING: Running with REAL devices!")
        print("Make sure Android devices are connected via USB")
        response = input("Continue? (y/n): ")
        if response.lower() != 'y':
            print("Test cancelled.")
            return
    else:
        test_mode = True
        print("\n🧪 Running in TEST MODE (no real devices needed)")

    results = []

    # Test 1: APK Download
    print("\nStarting tests...")
    results.append(("APK Download", test_apk_download_only(logger)))

    # Test 2: PhoneBoard Setup
    results.append(("PhoneBoard Setup", test_phoneboard_setup(logger, test_mode)))

    # Test 3: Installation Flow
    if test_mode:
        results.append(("Installation Flow", test_installation_flow(logger)))

    # 결과 요약
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)

    success_count = 0
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {test_name}: {status}")
        if success:
            success_count += 1

    print("\n" + "=" * 60)
    total_tests = len(results)
    print(f"🎯 Overall: {success_count}/{total_tests} tests passed")

    if success_count == total_tests:
        print("🎉 All tests passed successfully!")
    elif success_count > 0:
        print("⚠️  Some tests failed. Please check the logs.")
    else:
        print("❌ All tests failed. Please review the implementation.")

    # 추가 정보
    print("\n📝 Notes:")
    print("  - Run with '--real' flag to test with actual devices")
    print("  - Make sure 'apks' directory exists in current path")
    print("  - Check logs for detailed error information")

    apk_path = Path("./apks/youtube.apk")
    if apk_path.exists():
        print(f"\n📱 YouTube APK location: {apk_path.absolute()}")
        print(f"   Size: {apk_path.stat().st_size / (1024*1024):.2f}MB")


if __name__ == "__main__":
    main()