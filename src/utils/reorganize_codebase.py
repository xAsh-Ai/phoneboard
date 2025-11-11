"""
코드베이스 재구성 스크립트
모든 파일을 적절한 폴더로 이동
"""

import shutil
from pathlib import Path

# 기준 디렉토리
BASE_DIR = Path(__file__).parent

# 파일 분류 매핑
FILE_MAPPING = {
    # Core 파이프라인
    "src/core": [
        "orchestrator.py",
        "dispatcher.py",
        "device_agent.py",
        "executors.py",
        "advanced_executors.py",
        "preprocess.py",
        "mapping_join.py",
        "batching.py",
        "reporting_ops.py",
    ],

    # Device 관리
    "src/device": [
        "phoneboard_manager.py",
        "check_phoneboard_status.py",
        "ports.py",
    ],

    # Recovery 시스템
    "src/recovery": [
        "smart_recovery_system.py",
        "google_ban_recovery.py",
        "quick_reset_youtube.py",
        "factory_reset_automation.py",
        "notification_system.py",
    ],

    # NekoBox
    "src/nekobox": [
        "nekobox_profile_manager.py",
        "nekobox_vpn_controller.py",
        "nekobox_launcher.py",
        "nekobox_downloader.py",
        "simple_nekobox_profile_creator.py",
        "install_nekobox_all_devices.py",
    ],

    # YouTube
    "src/youtube": [
        "youtube_apk_manager.py",
        "youtube_apk_auto_installer.py",
        "youtube_apk_version_downloader.py",
        "enhanced_apk_downloader.py",
        "install_youtube_simple.py",
        "install_youtube_all_devices.py",
        "youtube_task_creator.py",
        "youtube_automation_comparison.py",
        "download_youtube_apk_manual.py",
    ],

    # Network
    "src/network": [
        "wifi_auto_connector.py",
        "wifi_auto_connector_improved.py",
        "network_connection_manager.py",
        "ethernet_sharing_manager.py",
        "static_ip_configurator.py",
        "network_solutions.py",
        "no_wifi_network_solution.py",
        "connect_devices_to_wifi.py",
    ],

    # Laixi
    "src/laixi": [
        "laixi_automation_bridge.py",
        "laixi_phoneboard_solution.py",
        "install_laixi_app.py",
    ],

    # Setup
    "src/setup": [
        "single_device_setup.py",
        "batch_device_setup.py",
    ],

    # Models
    "src/models": [
        "domain_models.py",
        "policies.py",
    ],

    # Utils
    "src/utils": [
        "simple_proxy.py",
        "remove_emojis.py",
        "fix_video_availability.py",
    ],

    # Tests - Core
    "tests/core": [
        "test_phoneboard.py",
        "test_phase2.py",
        "test_single_device.py",
    ],

    # Tests - YouTube
    "tests/youtube": [
        "test_auto_youtube_install.py",
        "test_complete_auto_youtube.py",
        "test_youtube_apk_flow.py",
        "test_youtube_automation.py",
        "test_real_devices_ui_detection.py",
    ],

    # Tests - NekoBox
    "tests/nekobox": [
        "nekobox_integration_test.py",
        "test_nekobox_quick.py",
        "test_nekobox_proxy_improved.py",
        "test_nekobox_profile_creation.py",
        "test_all_proxies.py",
        "test_proxy_properly.py",
    ],

    # Tests - Network
    "tests/network": [
        "test_wifi_connection_fixed.py",
        "diagnose_wifi_issue.py",
    ],

    # Tests - Setup
    "tests/setup": [
        "test_single_device_setup.py",
        "test_batch_device_setup.py",
        "test_device_initialization.py",
    ],

    # Tests - Laixi
    "tests/laixi": [
        "direct_script_test.py",
    ],
}


def move_files(dry_run=True):
    """파일 이동"""

    print("=" * 80)
    print("코드베이스 재구성 시작")
    print("=" * 80)

    moved_count = 0
    skipped_count = 0
    error_count = 0

    for target_dir, files in FILE_MAPPING.items():
        target_path = BASE_DIR / target_dir

        print(f"\n[{target_dir}]")

        for filename in files:
            source_path = BASE_DIR / filename
            dest_path = target_path / filename

            if not source_path.exists():
                print(f"  [SKIP] {filename} (파일 없음)")
                skipped_count += 1
                continue

            if dest_path.exists():
                print(f"  [SKIP] {filename} (이미 존재)")
                skipped_count += 1
                continue

            try:
                if dry_run:
                    print(f"  [DRY-RUN] {filename} -> {target_dir}/")
                else:
                    shutil.move(str(source_path), str(dest_path))
                    print(f"  [MOVED] {filename}")

                moved_count += 1

            except Exception as e:
                print(f"  [ERROR] {filename}: {e}")
                error_count += 1

    print("\n" + "=" * 80)
    print(f"[결과]")
    print(f"  이동: {moved_count}개")
    print(f"  스킵: {skipped_count}개")
    print(f"  오류: {error_count}개")
    print("=" * 80)


def create_init_files(dry_run=True):
    """__init__.py 파일 생성"""

    print("\n" + "=" * 80)
    print("__init__.py 파일 생성")
    print("=" * 80)

    init_dirs = [
        "src",
        "src/core",
        "src/device",
        "src/recovery",
        "src/nekobox",
        "src/youtube",
        "src/network",
        "src/laixi",
        "src/setup",
        "src/models",
        "src/utils",
        "tests",
        "tests/core",
        "tests/youtube",
        "tests/nekobox",
        "tests/network",
        "tests/setup",
        "tests/laixi",
        "gui",
    ]

    created_count = 0

    for dir_path in init_dirs:
        init_file = BASE_DIR / dir_path / "__init__.py"

        if init_file.exists():
            print(f"  [SKIP] {dir_path}/__init__.py (이미 존재)")
            continue

        try:
            if dry_run:
                print(f"  [DRY-RUN] {dir_path}/__init__.py")
            else:
                init_file.write_text("", encoding="utf-8")
                print(f"  [CREATED] {dir_path}/__init__.py")

            created_count += 1

        except Exception as e:
            print(f"  [ERROR] {dir_path}/__init__.py: {e}")

    print(f"\n[결과] {created_count}개 생성")


def main():
    """메인"""
    import sys

    # Dry-run 모드 (기본값)
    dry_run = "--execute" not in sys.argv

    if dry_run:
        print("\n[WARNING] DRY-RUN 모드 (실제로 파일을 이동하지 않음)")
        print("실제 실행: python reorganize_codebase.py --execute\n")
    else:
        print("\n[EXECUTE] 실행 모드 (파일을 실제로 이동함)\n")

        response = input("정말로 실행하시겠습니까? (yes/no): ").strip().lower()
        if response != "yes":
            print("취소되었습니다.")
            return

    # 1. __init__.py 생성
    create_init_files(dry_run)

    # 2. 파일 이동
    move_files(dry_run)

    if dry_run:
        print("\n[OK] Dry-run 완료!")
        print("실제 실행하려면: python reorganize_codebase.py --execute")
    else:
        print("\n[OK] 재구성 완료!")
        print("\n[다음 단계]")
        print("1. Import 경로 수정 (자동 스크립트 실행 예정)")
        print("2. 테스트 실행하여 확인")
        print("3. README.md 업데이트")


if __name__ == "__main__":
    main()
