"""
Step 0: Validate Option 1 Session Approach Setup

This script checks that all required components are properly installed and configured
before attempting to capture sessions or post comments.

Usage:
    python scripts/0_validate_setup.py
"""

import sys
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def check_python_version():
    """Check Python version >= 3.8"""
    logger.info("🐍 Checking Python version...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        logger.info(f"   ✓ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        logger.error(f"   ✗ Python {version.major}.{version.minor} (need 3.8+)")
        return False


def check_project_structure():
    """Check that key directories exist"""
    logger.info("📁 Checking project structure...")

    required_dirs = [
        Path("src/youtube"),
        Path("src/core"),
        Path("scripts"),
        Path("sessions"),  # Will be created if missing
    ]

    all_exist = True
    for dir_path in required_dirs:
        if dir_path.exists() and dir_path.is_dir():
            logger.info(f"   ✓ {dir_path}/")
        else:
            if dir_path.name == "sessions":
                dir_path.mkdir(parents=True, exist_ok=True)
                logger.info(f"   ✓ {dir_path}/ (created)")
            else:
                logger.error(f"   ✗ {dir_path}/ (missing)")
                all_exist = False

    return all_exist


def check_required_files():
    """Check that key source files exist"""
    logger.info("📄 Checking required source files...")

    required_files = [
        Path("src/youtube/session_manager.py"),
        Path("src/youtube/cdp_chrome_manager.py"),
        Path("src/core/session_injector.py"),
        Path("scripts/1_capture_session_from_device.py"),
        Path("scripts/2_post_comments_with_session.py"),
    ]

    all_exist = True
    for file_path in required_files:
        if file_path.exists() and file_path.is_file():
            size_kb = file_path.stat().st_size / 1024
            logger.info(f"   ✓ {file_path} ({size_kb:.1f}KB)")
        else:
            logger.error(f"   ✗ {file_path} (missing)")
            all_exist = False

    return all_exist


def check_python_packages():
    """Check that required Python packages are installed"""
    logger.info("📦 Checking Python packages...")

    packages = {
        'asyncio': '(builtin)',
        'pathlib': '(builtin)',
        'json': '(builtin)',
        'cryptography': 'For session encryption (Fernet)',
        'playwright': 'For browser automation (CDP)',
        'adb': 'For Android device communication',
    }

    all_installed = True
    for package, description in packages.items():
        try:
            if package == 'adb':
                # Special case: adb is usually from android-tools
                import subprocess
                result = subprocess.run(['adb', 'version'], capture_output=True, text=True, timeout=2)
                if result.returncode == 0:
                    logger.info(f"   ✓ adb (Android Debug Bridge) - {result.stdout.split()[0]}")
                else:
                    raise ImportError()
            elif package == 'asyncio':
                import asyncio
                logger.info(f"   ✓ {package} {description}")
            else:
                __import__(package)
                logger.info(f"   ✓ {package} {description}")
        except (ImportError, FileNotFoundError, Exception) as e:
            if package == 'adb':
                logger.error(f"   ✗ adb (Android Debug Bridge) - Install Android SDK Platform Tools")
                logger.error(f"      Windows: C:\\Program Files\\Android\\platform-tools\\adb.exe")
                logger.error(f"      Or: brew install android-platform-tools")
            else:
                logger.error(f"   ✗ {package} {description}")
                logger.error(f"      Install: pip install {package}")
            all_installed = False

    return all_installed


def check_playwright_browsers():
    """Check that Playwright browsers are installed"""
    logger.info("🌐 Checking Playwright browsers...")

    try:
        from pathlib import Path as PathlibPath
        playwright_dir = PathlibPath.home() / '.playwright'

        if playwright_dir.exists():
            chromium_dir = playwright_dir / 'chromium-*'
            import glob
            if glob.glob(str(chromium_dir)):
                logger.info(f"   ✓ Chromium browser installed")
                return True
            else:
                logger.error(f"   ✗ Chromium browser not found")
                logger.error(f"      Install: python -m playwright install chromium")
                return False
        else:
            logger.error(f"   ✗ Playwright directory not found: {playwright_dir}")
            logger.error(f"      Install: python -m playwright install chromium")
            return False
    except Exception as e:
        logger.error(f"   ✗ Error checking Playwright: {e}")
        logger.error(f"      Install: python -m playwright install chromium")
        return False


def check_adb_devices():
    """Check if any Android devices are connected"""
    logger.info("📱 Checking Android devices...")

    try:
        import subprocess
        result = subprocess.run(['adb', 'devices'], capture_output=True, text=True, timeout=5)

        lines = result.stdout.strip().split('\n')[1:]  # Skip "List of attached devices"
        devices = [line.split()[0] for line in lines if line.strip() and '\tdevice' in line]

        if devices:
            logger.info(f"   ✓ Found {len(devices)} connected device(s)")
            for device_id in devices:
                logger.info(f"      - {device_id}")
            return True
        else:
            logger.warning(f"   ⚠ No Android devices connected")
            logger.warning(f"      Connect via USB and enable ADB debugging in Settings")
            return False  # Warning, not critical
    except Exception as e:
        logger.error(f"   ✗ Error checking devices: {e}")
        return False


def check_encryption_key():
    """Check if encryption key exists or can be created"""
    logger.info("🔐 Checking encryption key...")

    try:
        from pathlib import Path as PathlibPath
        env_path = PathlibPath('.env')

        if env_path.exists():
            with open(env_path, 'r') as f:
                content = f.read()
                if 'ENCRYPTION_KEY=' in content:
                    logger.info(f"   ✓ Encryption key found in .env")
                    return True

        logger.warning(f"   ⚠ Encryption key not found")
        logger.warning(f"      Will be created automatically when SessionManager is used")
        return True  # Not critical, will be created on first use
    except Exception as e:
        logger.error(f"   ✗ Error checking encryption key: {e}")
        return True  # Not critical


def check_sessions_directory():
    """Check sessions directory and permissions"""
    logger.info("💾 Checking sessions directory...")

    try:
        from pathlib import Path as PathlibPath
        sessions_dir = PathlibPath('sessions')

        if not sessions_dir.exists():
            sessions_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"   ✓ Sessions directory created: {sessions_dir.absolute()}")
        else:
            logger.info(f"   ✓ Sessions directory exists: {sessions_dir.absolute()}")

        # Check write permissions
        test_file = sessions_dir / '.write_test'
        try:
            test_file.write_text('test')
            test_file.unlink()
            logger.info(f"   ✓ Write permissions verified")
            return True
        except PermissionError:
            logger.error(f"   ✗ No write permissions for {sessions_dir}")
            return False
    except Exception as e:
        logger.error(f"   ✗ Error checking sessions directory: {e}")
        return False


def main():
    """Run all validation checks"""
    logger.info("=" * 70)
    logger.info("🔍 Option 1 Session Approach - Setup Validation")
    logger.info("=" * 70)
    logger.info("")

    checks = [
        ("Python Version", check_python_version),
        ("Project Structure", check_project_structure),
        ("Required Files", check_required_files),
        ("Python Packages", check_python_packages),
        ("Playwright Browsers", check_playwright_browsers),
        ("ADB Devices", check_adb_devices),
        ("Encryption Key", check_encryption_key),
        ("Sessions Directory", check_sessions_directory),
    ]

    results = {}
    for check_name, check_func in checks:
        try:
            results[check_name] = check_func()
            logger.info("")
        except Exception as e:
            logger.error(f"   ✗ Unexpected error: {e}")
            results[check_name] = False
            logger.info("")

    # Summary
    logger.info("=" * 70)
    logger.info("📊 Validation Summary")
    logger.info("=" * 70)

    critical_checks = [
        "Python Version",
        "Project Structure",
        "Required Files",
        "Python Packages",
        "Playwright Browsers",
        "Sessions Directory",
    ]

    passed = sum(1 for name, result in results.items() if result)
    total = len(results)

    logger.info("")
    for check_name, result in results.items():
        status = "✅" if result else ("⚠️ " if check_name == "ADB Devices" else "❌")
        is_critical = " (CRITICAL)" if check_name in critical_checks and not result else ""
        logger.info(f"{status} {check_name}{is_critical}")

    logger.info("")
    logger.info(f"Result: {passed}/{total} checks passed")

    # Determine readiness
    critical_passed = all(
        results[name] for name in critical_checks
        if name in results
    )

    logger.info("")
    if critical_passed:
        if results.get("ADB Devices", False):
            logger.info("✅ READY: All systems operational. You can run the scripts now:")
            logger.info("")
            logger.info("   Step 1: Capture session from logged-in device")
            logger.info("   $ python scripts/1_capture_session_from_device.py --device <DEVICE_ID>")
            logger.info("")
            logger.info("   Step 2: Post comment using saved session")
            logger.info("   $ python scripts/2_post_comments_with_session.py \\")
            logger.info("       --device <DEVICE_ID> \\")
            logger.info("       --video-url \"https://www.youtube.com/watch?v=...\" \\")
            logger.info("       --comment \"좋은 영상입니다!\"")
            logger.info("")
        else:
            logger.info("⚠️  ALMOST READY: Connect an Android device via USB to proceed:")
            logger.info("")
            logger.info("   1. Enable Developer Options on Android device")
            logger.info("   2. Enable USB Debugging in Developer Options")
            logger.info("   3. Connect device via USB")
            logger.info("   4. Run: adb devices")
            logger.info("   5. Re-run this script to confirm device detection")
            logger.info("")
    else:
        logger.error("")
        logger.error("❌ NOT READY: Fix critical issues above before proceeding")
        logger.error("")
        logger.error("Common fixes:")
        logger.error("  - Install Playwright: pip install playwright")
        logger.error("  - Install Playwright browsers: python -m playwright install chromium")
        logger.error("  - Install Android SDK: brew install android-platform-tools")
        logger.error("")

    logger.info("=" * 70)

    return 0 if critical_passed else 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
