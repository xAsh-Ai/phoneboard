"""
폰보드 하드웨어 관리 모듈
실제 연결된 Android 디바이스들을 관리하고 제어합니다.
"""

# ============================================================================
# APK INSTALLATION DISABLED (2025-11-03)
# ----------------------------------------------------------------------------
# Reason: Simplified workflow - manual installation now required
#
# IMPORTANT: Users must install YouTube app on devices BEFORE running automation.
#
# Manual Installation Options:
#   1. Google Play Store (recommended)
#   2. Sideload APK (youtube.apk from APKMirror/APKPure)
#
# Compatible Versions: YouTube 18.x or later
#
# To Restore Automatic Installation:
#   - Uncomment APK-related code below
#   - Change auto_install_youtube default back to True
#   - See docs/guides/MANUAL_YOUTUBE_INSTALLATION.md
# ============================================================================

from __future__ import annotations
import subprocess
import time
from typing import List, Dict, Optional
from pathlib import Path

from adapters.app_logger import AppLogger
# APK INSTALLATION DISABLED - Imports commented out
# from youtube_apk_manager import YouTubeAPKManager
# from youtube_apk_auto_installer import YouTubeAPKAutoInstaller
# from enhanced_apk_downloader import ensure_youtube_apk_ready


class PhoneBoardManager:
    """폰보드 하드웨어 관리자"""
    
    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.connected_devices: Dict[str, Dict] = {}
        # APK INSTALLATION DISABLED
        # self.apk_manager = YouTubeAPKManager(logger)
        # self.auto_installer = YouTubeAPKAutoInstaller(logger)
    
    def scan_devices(self) -> List[str]:
        """연결된 Android 디바이스 스캔"""
        try:
            adb_path = self._get_adb_path()
            result = subprocess.run([adb_path, 'devices'], capture_output=True, text=True, timeout=10)
            
            if result.returncode != 0:
                self.logger.error(f"ADB command failed: {result.stderr}")
                return []
            
            devices = []
            lines = result.stdout.strip().split('\n')[1:]  # 첫 줄 "List of devices attached" 제외
            
            for line in lines:
                if line.strip() and '\tdevice' in line:
                    device_id = line.split('\t')[0]
                    devices.append(device_id)
            
            self.logger.info(f"Found {len(devices)} connected devices: {devices}")
            return devices
            
        except subprocess.TimeoutExpired:
            self.logger.error("ADB devices command timed out")
            return []
        except FileNotFoundError:
            self.logger.error("ADB not found. Please install Android SDK Platform Tools")
            return []
        except Exception as e:
            self.logger.error(f"Failed to scan devices: {e}")
            return []
    
    def check_device_status(self, device_id: str) -> Dict[str, str]:
        """개별 디바이스 상태 체크"""
        try:
            # 디바이스 정보 수집
            info = {}
            
            # Android 버전
            result = self._adb_command(device_id, 'shell getprop ro.build.version.release')
            info['android_version'] = result.stdout.strip() if result.returncode == 0 else "Unknown"
            
            # 디바이스 모델
            result = self._adb_command(device_id, 'shell getprop ro.product.model')
            info['model'] = result.stdout.strip() if result.returncode == 0 else "Unknown"
            
            # 화면 해상도
            result = self._adb_command(device_id, 'shell wm size')
            info['resolution'] = result.stdout.strip() if result.returncode == 0 else "Unknown"
            
            # YouTube 앱 설치 여부
            result = self._adb_command(device_id, 'shell pm list packages com.google.android.youtube')
            info['youtube_installed'] = 'com.google.android.youtube' in result.stdout
            
            # 화면 잠금 상태
            result = self._adb_command(device_id, 'shell dumpsys power | grep "mWakefulness"')
            info['screen_awake'] = 'Awake' in result.stdout if result.returncode == 0 else False
            
            self.logger.info(f"Device {device_id} status: {info}")
            return info
            
        except Exception as e:
            self.logger.error(f"Failed to check device {device_id}: {e}")
            return {'error': str(e)}
    
    def initialize_device(self, device_id: str) -> bool:
        """디바이스 초기화 (화면 켜기, 잠금 해제 등)"""
        try:
            self.logger.info(f"Initializing device {device_id}...")
            
            # 화면 켜기
            self._adb_command(device_id, 'shell input keyevent KEYCODE_WAKEUP')
            time.sleep(1)
            
            # 잠금 해제 (스와이프 업)
            self._adb_command(device_id, 'shell input swipe 500 1500 500 500')
            time.sleep(1)
            
            # 홈 화면으로
            self._adb_command(device_id, 'shell input keyevent KEYCODE_HOME')
            time.sleep(1)
            
            self.logger.info(f"Device {device_id} initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize device {device_id}: {e}")
            return False
    
    # APK INSTALLATION DISABLED - Method commented out
    # def install_youtube_if_needed(self, device_id: str, force_install: bool = False) -> bool:
    #     """YouTube 앱이 없으면 자동 다운로드 후 설치"""
    #     try:
    #         # YouTube 앱 확인
    #         result = self._adb_command(device_id, 'shell pm list packages com.google.android.youtube')
    #
    #         if not force_install and 'com.google.android.youtube' in result.stdout:
    #             self.logger.info(f"✅ YouTube already installed on {device_id}")
    #             return True
    #
    #         self.logger.info(f"📱 {device_id} - YouTube 설치 시작...")
    #
    #         # 1단계: APK 자동 확보 (다운로드 포함)
    #         self.logger.info(f"📥 YouTube APK 자동 확보 중...")
    #         if not self.apk_manager.ensure_youtube_apk():
    #             self.logger.error(f"❌ YouTube APK 확보 실패 - {device_id} 설치 중단")
    #             return False
    #
    #         # 2단계: APK 설치
    #         apk_path = self.apk_manager.get_local_apk_path()
    #         self.logger.info(f"📦 Installing YouTube on {device_id}...")
    #
    #         # 기존 YouTube 제거 (재설치 시)
    #         if force_install:
    #             self.logger.info(f"🗑️ Removing existing YouTube from {device_id}...")
    #             self._adb_command(device_id, 'shell pm uninstall com.google.android.youtube')
    #             time.sleep(2)
    #
    #         # APK 설치 실행
    #         result = self._adb_command(device_id, f'install -r "{apk_path}"')
    #
    #         if result.returncode == 0:
    #             self.logger.info(f"✅ YouTube installed successfully on {device_id}")
    #
    #             # 설치 후 검증
    #             time.sleep(3)
    #             verify_result = self._adb_command(device_id, 'shell pm list packages com.google.android.youtube')
    #             if 'com.google.android.youtube' in verify_result.stdout:
    #                 self.logger.info(f"🔍 YouTube installation verified on {device_id}")
    #                 return True
    #             else:
    #                 self.logger.error(f"❌ YouTube installation verification failed on {device_id}")
    #                 return False
    #         else:
    #             self.logger.error(f"❌ Failed to install YouTube on {device_id}: {result.stderr}")
    #
    #             # 설치 실패 시 대체 방안 시도
    #             return self._try_alternative_installation(device_id, apk_path)
    #
    #     except Exception as e:
    #         self.logger.error(f"❌ Failed to install YouTube on {device_id}: {e}")
    #         return False

    # APK INSTALLATION DISABLED - Method commented out
    # def _try_alternative_installation(self, device_id: str, apk_path: Path) -> bool:
    #     """대체 설치 방법 시도"""
    #     try:
    #         self.logger.info(f"🔄 Trying alternative installation methods for {device_id}...")
    #
    #         # 방법 1: 강제 설치 (기존 앱 덮어쓰기)
    #         self.logger.info(f"🔄 Method 1: Force install with -r -d flags")
    #         result = self._adb_command(device_id, f'install -r -d "{apk_path}"')
    #         if result.returncode == 0:
    #             self.logger.info(f"✅ Alternative method 1 succeeded on {device_id}")
    #             return True
    #
    #         # 방법 2: 기존 앱 완전 제거 후 재설치
    #         self.logger.info(f"🔄 Method 2: Complete uninstall and reinstall")
    #         self._adb_command(device_id, 'shell pm uninstall com.google.android.youtube')
    #         time.sleep(3)
    #
    #         result = self._adb_command(device_id, f'install "{apk_path}"')
    #         if result.returncode == 0:
    #             self.logger.info(f"✅ Alternative method 2 succeeded on {device_id}")
    #             return True
    #
    #         # 방법 3: 사용자 데이터 유지하며 설치
    #         self.logger.info(f"🔄 Method 3: Install with -k flag (keep data)")
    #         result = self._adb_command(device_id, f'install -r -k "{apk_path}"')
    #         if result.returncode == 0:
    #             self.logger.info(f"✅ Alternative method 3 succeeded on {device_id}")
    #             return True
    #
    #         self.logger.error(f"❌ All installation methods failed for {device_id}")
    #         return False
    #
    #     except Exception as e:
    #         self.logger.error(f"❌ Alternative installation failed for {device_id}: {e}")
    #         return False
    
    def setup_all_devices(self, auto_install_youtube: bool = False, force_reinstall: bool = False) -> List[str]:
        """모든 연결된 디바이스 설정"""
        # ============================================================================
        # NOTE: APK INSTALLATION NOW REQUIRES MANUAL SETUP (2025-11-03)
        # ----------------------------------------------------------------------------
        # Before running automation, ensure YouTube app is installed on all devices:
        #
        # Option 1 (Recommended): Install via Google Play Store
        #   - Open Play Store on device
        #   - Search for "YouTube"
        #   - Install (requires Google account)
        #
        # Option 2: Sideload APK manually
        #   - Download YouTube APK from APKMirror or APKPure
        #   - Transfer to device: adb push youtube.apk /sdcard/
        #   - Install: adb shell pm install /sdcard/youtube.apk
        #
        # Compatible Versions: YouTube 18.x or later
        #
        # Verification:
        #   - adb shell pm list packages | grep youtube
        #   - Should see: package:com.google.android.youtube
        #
        # For detailed guide, see: docs/guides/MANUAL_YOUTUBE_INSTALLATION.md
        # ============================================================================
        devices = self.scan_devices()
        ready_devices = []
        failed_devices = []
        
        if not devices:
            self.logger.error("❌ 연결된 디바이스가 없습니다!")
            return []
        
        self.logger.info(f"🚀 {len(devices)}대 디바이스 설정 시작...")
        
        # APK INSTALLATION DISABLED - Batch acquisition block commented out
        # # 1단계: YouTube 완전 자동 확보 및 설치
        # if auto_install_youtube:
        #     self.logger.info("🔥 YouTube 완전 자동 확보 시스템 시작...")
        #
        #     # 향상된 다운로더로 먼저 APK 확보 시도
        #     apk_path = ensure_youtube_apk_ready(self.logger, force_download=force_reinstall)
        #
        #     if apk_path and apk_path.exists():
        #         self.logger.info(f"✅ Enhanced downloader secured APK: {apk_path}")
        #         # APK 확보 성공 시 자동 설치 진행
        #         if self.auto_installer.ensure_youtube_ready(devices):
        #             self.logger.info("✅ YouTube 완전 자동 설정 완료!")
        #             auto_install_youtube = False  # 이미 모든 디바이스에 설치됨
        #         else:
        #             self.logger.warning("⚠️ Auto installation failed - proceeding with individual installation")
        #     else:
        #         self.logger.warning("⚠️ Enhanced downloader failed - trying original auto installer")
        #         # 기존 자동 설치 시스템으로 폴백
        #         if self.auto_installer.ensure_youtube_ready(devices):
        #             self.logger.info("✅ YouTube setup completed with fallback installer")
        #             auto_install_youtube = False
        #         else:
        #             # 마지막으로 기본 APK 매니저 시도
        #             if not self.apk_manager.ensure_youtube_apk(force_download=force_reinstall):
        #                 self.logger.warning("⚠️ All APK acquisition methods failed - manual mode")
        #                 auto_install_youtube = False
        
        # 2단계: 각 디바이스 개별 설정
        for i, device_id in enumerate(devices, 1):
            self.logger.info(f"📱 [{i}/{len(devices)}] Setting up device {device_id}...")
            
            try:
                # 상태 체크
                status = self.check_device_status(device_id)
                if 'error' in status:
                    self.logger.error(f"❌ Device {device_id} status check failed")
                    failed_devices.append(device_id)
                    continue
                
                # 디바이스 초기화
                if not self.initialize_device(device_id):
                    self.logger.error(f"❌ Device {device_id} initialization failed")
                    failed_devices.append(device_id)
                    continue
                
                # APK INSTALLATION DISABLED - Individual install call commented out
                # # YouTube 자동 설치
                # youtube_success = True
                # if auto_install_youtube:
                #     self.logger.info(f"📦 [{i}/{len(devices)}] Installing YouTube on {device_id}...")
                #     youtube_success = self.install_youtube_if_needed(device_id, force_install=force_reinstall)
                #
                #     if youtube_success:
                #         self.logger.info(f"✅ YouTube installation completed on {device_id}")
                #     else:
                #         self.logger.warning(f"⚠️ YouTube installation failed on {device_id}")
                youtube_success = True  # Assume YouTube is already installed manually
                
                # 디바이스 준비 완료
                ready_devices.append(device_id)
                status['youtube_auto_installed'] = youtube_success
                self.connected_devices[device_id] = status
                
                self.logger.info(f"✅ [{i}/{len(devices)}] Device {device_id} setup completed")
                
            except Exception as e:
                self.logger.error(f"❌ Device {device_id} setup failed: {e}")
                failed_devices.append(device_id)
                continue
        
        # 3단계: 설정 결과 요약
        self.logger.info("=" * 60)
        self.logger.info(f"🎯 폰보드 설정 완료!")
        self.logger.info(f"✅ 성공: {len(ready_devices)}대")
        if failed_devices:
            self.logger.info(f"❌ 실패: {len(failed_devices)}대 - {failed_devices}")
        
        if ready_devices:
            self.logger.info(f"📱 준비된 디바이스: {ready_devices}")
            
            # YouTube 설치 상태 요약
            if auto_install_youtube:
                youtube_installed = sum(1 for device_id in ready_devices 
                                     if self.connected_devices[device_id].get('youtube_auto_installed', False))
                self.logger.info(f"📺 YouTube 설치 완료: {youtube_installed}/{len(ready_devices)}대")
                
                if youtube_installed < len(ready_devices):
                    self.logger.warning("⚠️ 일부 디바이스에서 YouTube 설치 실패")
                    self.logger.info("💡 수동 설치 방법:")
                    self.logger.info("1. YouTube APK를 ./apks/youtube.apk에 배치")
                    self.logger.info("2. force_reinstall=True로 재실행")
        else:
            self.logger.error("❌ 사용 가능한 디바이스가 없습니다!")
        
        return ready_devices
    
    def _get_adb_path(self) -> str:
        """ADB 실행파일 경로 반환"""
        # Windows에서 Laixi 설치된 경로 (직접 실행 테스트)
        laixi_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

        # Path.exists()가 실패할 수 있으므로 직접 실행 테스트
        try:
            result = subprocess.run([laixi_path, 'version'],
                                    capture_output=True,
                                    text=True,
                                    timeout=5)
            if result.returncode == 0:
                self.logger.info(f"✓ ADB found at Laixi path: {laixi_path}")
                return laixi_path
        except Exception as e:
            self.logger.debug(f"Laixi ADB test failed: {e}")

        # PATH에서 찾기
        try:
            result = subprocess.run(['where', 'adb'], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                path = result.stdout.strip().split('\n')[0]
                self.logger.info(f"✓ ADB found in PATH: {path}")
                return path
        except Exception as e:
            self.logger.debug(f"PATH ADB search failed: {e}")

        # 최후의 수단: 'adb' 명령어 직접 사용 (PATH에 있을 경우 동작)
        self.logger.warning("⚠ Using default 'adb' command - may fail if not in PATH")
        return 'adb'
    
    def _adb_command(self, device_id: str, cmd: str) -> subprocess.CompletedProcess:
        """ADB 명령어 실행"""
        adb_path = self._get_adb_path()
        full_cmd = f'"{adb_path}" -s {device_id} {cmd}'
        return subprocess.run(full_cmd, shell=True, capture_output=True, text=True, timeout=30)
    
    def take_screenshot(self, device_id: str, save_path: Optional[Path] = None) -> Optional[Path]:
        """디바이스 스크린샷 촬영"""
        try:
            if save_path is None:
                save_path = Path(f"./screenshots/screenshot_{device_id}_{int(time.time())}.png")
            
            save_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 스크린샷 촬영
            self._adb_command(device_id, 'shell screencap -p /sdcard/screenshot.png')
            
            # PC로 복사
            result = self._adb_command(device_id, f'pull /sdcard/screenshot.png "{save_path}"')
            
            if result.returncode == 0:
                self.logger.info(f"Screenshot saved: {save_path}")
                return save_path
            else:
                self.logger.error(f"Failed to save screenshot: {result.stderr}")
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to take screenshot on {device_id}: {e}")
            return None


def check_adb_installation() -> bool:
    """ADB 설치 여부 확인"""
    try:
        # Windows에서 winget으로 설치된 경로 확인
        windows_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        if Path(windows_path).exists():
            result = subprocess.run([windows_path, 'version'], capture_output=True, text=True, timeout=5)
            return result.returncode == 0
        
        # PATH에서 확인
        result = subprocess.run(['adb', 'version'], capture_output=True, text=True, timeout=5)
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


if __name__ == "__main__":
    # 테스트 실행
    from adapters.app_logger import AppLogger
    
    logger = AppLogger()
    
    if not check_adb_installation():
        logger.error("ADB not installed. Please install Android SDK Platform Tools")
        exit(1)
    
    manager = PhoneBoardManager(logger)
    devices = manager.setup_all_devices()
    
    if devices:
        logger.info(f"폰보드 준비 완료! 사용 가능한 디바이스: {len(devices)}개")
        for device_id in devices:
            screenshot = manager.take_screenshot(device_id)
            if screenshot:
                logger.info(f"테스트 스크린샷: {screenshot}")
    else:
        logger.error("사용 가능한 디바이스가 없습니다. USB 연결과 개발자 옵션을 확인하세요.")
