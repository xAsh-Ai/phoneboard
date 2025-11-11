"""
Single Device Simple Test - Minimal PhoneBoard Test
Tests with 1 real Android device - Browser-based YouTube access with Google login
"""
import subprocess
import time
from pathlib import Path
import sys
import json
import requests
import shutil
from typing import Optional
import webbrowser

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src"))

from adapters.app_logger import AppLogger

# Import after path setup to avoid module errors
from src.youtube.natural_google_login import NaturalGoogleLogin, GoogleAccount

def load_google_account(device_id):
    """Load Google account for the device from config"""
    config_path = Path("config/google_accounts.json")

    if not config_path.exists():
        print(f"  [ERROR] Config file not found: {config_path}")
        return None

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        accounts = data.get("accounts", [])

        # Try to find account with device affinity
        for acc_data in accounts:
            if acc_data.get("device_affinity") == device_id:
                print(f"  [INFO] Found account with device affinity: {acc_data['email']}")
                return GoogleAccount(
                    email=acc_data["email"],
                    password=acc_data["password"],
                    recovery_email=acc_data.get("recovery_email", "")
                )

        # Fallback: use first available account
        if accounts:
            acc_data = accounts[0]
            print(f"  [INFO] Using first available account: {acc_data['email']}")
            return GoogleAccount(
                email=acc_data["email"],
                password=acc_data["password"],
                recovery_email=acc_data.get("recovery_email", "")
            )

        print("  [ERROR] No Google accounts found in config")
        return None

    except Exception as e:
        print(f"  [ERROR] Failed to load account: {e}")
        return None

def run_adb_command(device_id, command, timeout=10):
    """Execute ADB command"""
    adb_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
    # device_id가 비어있으면 -s 옵션 없이 실행 (devices 명령용)
    if device_id:
        full_command = f'"{adb_path}" -s {device_id} {command}'
    else:
        full_command = f'"{adb_path}" {command}'
    print(f"  Executing: {command[:50]}...")
    try:
        result = subprocess.run(full_command, shell=True, capture_output=True, text=True, timeout=timeout)
        return result.returncode == 0, result.stdout
    except Exception as e:
        print(f"  [ERROR] {e}")
        return False, str(e)

def _search_local_apk_cache(logger: AppLogger) -> Optional[Path]:
    """로컬 시스템에서 Chrome APK 파일을 검색합니다."""
    logger.info("  [SEARCH] 로컬 시스템에서 Chrome APK 검색 중...")
    search_paths = [
        Path.home() / "Downloads",
        Path.home() / "Desktop",
        Path("./"),
    ]
    for path in search_paths:
        if not path.exists():
            continue
        for apk_file in path.glob("*chrome*.apk"):
            if apk_file.stat().st_size > 50 * 1024 * 1024: # 50MB 이상
                logger.info(f"  [FOUND] 로컬에서 APK 파일 발견: {apk_file}")
                return apk_file
    return None

def install_chrome_if_needed(device_id: str, logger: AppLogger) -> bool:
    """
    기기에 Chrome이 설치되어 있지 않으면, 여러 방법을 통해 자동으로 확보하고 설치합니다.
    """
    logger.info("  [INFO] Chrome 설치 여부 확인 중...")
    success, output = run_adb_command(device_id, "shell pm list packages com.android.chrome")
    if success and "com.android.chrome" in output:
        logger.info("  [OK] Chrome이 이미 설치되어 있습니다.")
        return True
    
    logger.warning("  [WARN] Chrome이 설치되어 있지 않습니다. 자동 설치를 시작합니다...")
    
    # 1. 로컬 apks/ 폴더 확인
    apk_dir = Path("./apks")
    apk_dir.mkdir(exist_ok=True)
    chrome_apk_path = apk_dir / "chrome.apk"
    
    if chrome_apk_path.exists() and chrome_apk_path.stat().st_size > 50 * 1024 * 1024:
        logger.info(f"  [OK] 로컬에 캐시된 Chrome APK를 사용합니다: {chrome_apk_path}")
    else:
        logger.info("  [INFO] 로컬 캐시 없음. 웹에서 다운로드를 시도합니다.")
        
        # 2. 웹에서 다운로드 시도 (다중 소스)
        download_sources = [
            "https://d.apkpure.com/b/APK/com.android.chrome?version=latest",
            "https://www.apkmirror.com/wp-content/themes/APKMirror/download.php?id=4185533" # 특정 버전 링크
        ]
        
        download_success = False
        for i, url in enumerate(download_sources, 1):
            logger.info(f"  [DOWNLOAD] 시도 {i}/{len(download_sources)}: {url[:50]}...")
            try:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                response = requests.get(url, headers=headers, stream=True, timeout=300, allow_redirects=True)
                response.raise_for_status()

                with open(chrome_apk_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                
                if chrome_apk_path.stat().st_size > 50 * 1024 * 1024:
                    logger.info(f"  [OK] Chrome APK 다운로드 성공!")
                    download_success = True
                    break
                else:
                    logger.warning("  [WARN] 다운로드된 파일이 너무 작습니다. 다음 소스를 시도합니다.")
                    chrome_apk_path.unlink() # 잘못된 파일 삭제

            except requests.RequestException as e:
                logger.warning(f"  [WARN] 소스 {i} 다운로드 실패: {e}")
                continue
        
        if not download_success:
            # 3. 로컬 시스템 캐시 검색 (최후의 수단)
            logger.warning("  [WARN] 모든 웹 다운로드 실패. 로컬 시스템을 검색합니다.")
            found_apk = _search_local_apk_cache(logger)
            if found_apk:
                shutil.copy2(found_apk, chrome_apk_path)
                logger.info(f"  [OK] 로컬 시스템에서 찾은 APK를 사용합니다: {chrome_apk_path}")
            else:
                logger.error("  [FATAL] 모든 자동 APK 확보 방법이 실패했습니다.")
                logger.info("  [ACTION] 브라우저를 열어 수동 다운로드를 도와드리겠습니다.")
                manual_download_url = "https://www.apkmirror.com/apk/google-inc/chrome/chrome-108-0-5359-128/google-chrome-fast-secure-108-0-5359-128-android-apk-download/"
                webbrowser.open(manual_download_url)
                logger.info("  1. 열린 웹 페이지에서 'DOWNLOAD APK' 버튼을 눌러 파일을 받으세요.")
                logger.info(f"  2. 다운로드한 파일의 이름을 'chrome.apk'로 변경하세요.")
                logger.info(f"  3. 해당 파일을 '{apk_dir.resolve()}' 폴더에 넣은 후, 스크립트를 다시 실행해주세요.")
                return False

    # 4. APK 설치
    logger.info("  [INSTALL] Chrome APK 설치 중... (시간이 걸릴 수 있습니다)")
    # '-r'은 재설치, '-d'는 다운그레이드 허용 옵션입니다.
    success, output = run_adb_command(device_id, f"install -r -d \"{chrome_apk_path}\"", timeout=120)
    
    if success and "Success" in output:
        logger.info("  [SUCCESS] ✅ Chrome 설치 성공!")
        return True
    else:
        logger.error("  [ERROR] ❌ Chrome 설치 실패.")
        logger.error(f"  ADB Output: {output}")
        return False

def test_single_device():
    """
    최소 테스트: 1대 디바이스로 브라우저에서 YouTube 웹사이트 접속
    """
    print("=" * 80)
    print("SINGLE DEVICE SIMPLE TEST - Browser YouTube Access")
    print("=" * 80)
    print()

    # 연결된 디바이스 확인
    print("[Step 1] Checking Connected Devices")
    print("-" * 40)
    success, output = run_adb_command("", "devices")
    if success:
        lines = [l for l in output.split('\n') if l.strip() and 'List of devices' not in l]
        if lines:
            device_id = lines[0].split('\t')[0]
            print(f"[OK] Found device: {device_id}")
        else:
            print("[ERROR] No devices connected!")
            print("\nPlease connect an Android device via USB")
            return
    else:
        print(f"[ERROR] ADB command failed!")
        return
    print()

    # 디바이스 정보 확인
    print("[Step 2] Device Information")
    print("-" * 40)
    success, output = run_adb_command(device_id, "shell getprop ro.product.model")
    if success:
        model = output.strip()
        print(f"  Model: {model}")

    success, output = run_adb_command(device_id, "shell getprop ro.build.version.release")
    if success:
        android_version = output.strip()
        print(f"  Android: {android_version}")
    print()

    # 브라우저 확인 (YouTube 앱이 아닌 브라우저 사용)
    print("[Step 3] Checking Browser (Samsung Browser)")
    print("-" * 40)
    success, output = run_adb_command(device_id, "shell pm list packages")
    if success and ("browser" in output.lower() or "chrome" in output.lower()):
        print("  [OK] Browser is installed")
        if "sbrowser" in output.lower():
            print("  [INFO] Samsung Browser detected")
        if "chrome" in output.lower():
            print("  [INFO] Chrome detected")
        print("  [INFO] Will use browser to access YouTube website")
    else:
        print("  [ERROR] No browser found")
        print("  Please install Chrome or Samsung Browser")
        return
    print()
    
    # Chrome 자동 설치 로직 추가
    logger = AppLogger()
    chrome_installed = "chrome" in output.lower()
    if not chrome_installed:
        chrome_installed = install_chrome_if_needed(device_id, logger)
        if not chrome_installed:
            print("\n[FATAL] Chrome is required for this test but could not be installed. Exiting.")
            return
    print()

    # 화면 깨우기 (ADB는 여전히 유용)
    print("[Step 4] Waking Up Device")
    print("-" * 40)
    run_adb_command(device_id, "shell input keyevent KEYCODE_WAKEUP")
    time.sleep(1)
    print("  [OK] Screen woken up")
    print()

    # Step 5: Google Login Automation (NaturalGoogleLogin 사용)
    print("[Step 5] Google Login Automation")
    print("-" * 40)

    # Load Google account credentials
    print("  [INFO] Loading Google account from config...")
    account = load_google_account(device_id)

    if not account:
        print("  [ERROR] No Google account available for this device")
        print("  [INFO] Skipping login, navigating to YouTube without login...")
    else:
        print(f"  [OK] Account loaded: {account.email}")

        # -------------------------------------------------------------------
        # [중요] Appium 대신 NaturalGoogleLogin 사용으로 변경
        # -------------------------------------------------------------------
        logger = AppLogger()
        login_system = NaturalGoogleLogin(device_id, logger)

        # 자연스러운 로그인 흐름 실행
        result = login_system.natural_google_login(account, max_retries=2)

        if result.get("success"):
            print(f"  [OK] Login {result['status']}: {result['message']}")
            # 로그인 성공 후 YouTube 비디오 페이지로 이동
            test_video_id = "dQw4w9WgXcQ"
            youtube_url = f"https://www.youtube.com/watch?v={test_video_id}"
            login_system.open_browser(youtube_url)
            login_system.take_screenshot("final_youtube_page")
        else:
            print(f"  [ERROR] Login failed: {result['message']}")
            if result["status"] == "CHALLENGE_2FA":
                print("  [INFO] 2FA detected - manual intervention needed")
            print("  [INFO] Continuing to YouTube anyway...")

    print()

    # 결과 요약
    print("=" * 80)
    print("TEST COMPLETED")
    print("=" * 80)
    print()
    print("What to check:")
    print("   1. Did Google login succeed? (Check login status in output above)")
    print("   2. Was the YouTube video page opened successfully?")
    print("   3. Check the screenshot in 'screenshots/debug/' to verify the final state.")
    print()
    print("Next steps (다음 단계):")
    print("   - If successful, this NaturalGoogleLogin logic can be integrated into the main system.")
    print("   - (만약 성공했다면, 이 NaturalGoogleLogin 로직을 메인 시스템에 통합할 수 있습니다.)")
    print("   - If failed, check the ADB logs and screenshots in ./screenshots/debug/.")
    print("   - (만약 실패했다면, ADB 로그와 ./screenshots/debug/ 폴더의 스크린샷을 확인하세요.)")
    print()

if __name__ == "__main__":
    try:
        test_single_device()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
