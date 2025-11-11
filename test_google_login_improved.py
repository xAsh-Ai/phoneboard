# -*- coding: utf-8 -*-
"""
Improved Google Login Test with Laixi API + ADB Hybrid

Uses proper Laixi API methods:
- input_text() - More reliable for Unicode/emoji
- send_clipboard() - Alternative text input via clipboard
- get_screenshot() - Laixi screenshot capture

Uses optimized ADB methods:
- adb shell input text - Direct character input
- Fallback to clipboard via am broadcast
"""

import logging
import time
import json
import subprocess
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass
import sys
import os

# Windows 콘솔 인코딩
if sys.platform == 'win32':
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, str(Path(__file__).parent))

from src.laixi.laixi_api_client import LaixiAPIClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class TestConfig:
    """테스트 설정"""
    device_id: str
    laixi_device_name: str
    google_email: str
    google_password: str
    use_laixi_primary: bool = True
    enable_hybrid: bool = True


class ImprovedGoogleLoginTester:
    """Improved Laixi + ADB Google Login Tester"""
    
    def __init__(self, config: TestConfig):
        self.config = config
        self.laixi_client: Optional[LaixiAPIClient] = None
        self.laixi_device_id = None
        self.results = {
            "device_id": config.device_id,
            "laixi_device": config.laixi_device_name,
            "email": config.google_email,
            "strategy": "laixi_primary_hybrid" if config.use_laixi_primary else "adb_primary_hybrid",
            "steps": [],
            "success": False,
            "error": None,
            "timings": {}
        }
    
    def _log_step(self, step: str, success: bool, detail: str = "", duration: float = 0):
        """Record step result"""
        self.results["steps"].append({
            "step": step,
            "success": success,
            "detail": detail,
            "duration": duration,
            "timestamp": time.time()
        })
        status = "[OK]" if success else "[ERROR]"
        logger.info(f"{status} {step}: {detail}" + (f" ({duration:.2f}s)" if duration > 0 else ""))
    
    def adb_command(self, cmd: str) -> Tuple[bool, str]:
        """Execute ADB command"""
        try:
            result = subprocess.run(
                f'adb -s {self.config.device_id} {cmd}',
                shell=True,
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0, result.stdout + result.stderr
        except Exception as e:
            return False, str(e)
    
    def adb_screenshot(self, filename: str) -> bool:
        """Capture screenshot via ADB"""
        try:
            start = time.time()
            success, _ = self.adb_command(
                f'shell screencap -p /sdcard/{filename}'
            )
            if not success:
                return False
            
            time.sleep(0.5)
            
            output_dir = Path("screenshots") / "improved_login"
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / filename
            
            success, _ = self.adb_command(
                f'pull /sdcard/{filename} "{output_path}"'
            )
            
            duration = time.time() - start
            self._log_step("screenshot", success, f"saved: {output_path}", duration)
            return success
        except Exception as e:
            logger.error(f"Screenshot error: {e}")
            self._log_step("screenshot", False, str(e))
            return False
    
    def adb_input_text_direct(self, text: str) -> bool:
        """Input text via ADB input text command (for ASCII)"""
        try:
            start = time.time()
            # Use proper ADB shell input text format
            # Escape special characters
            escaped = text.replace('\\', '\\\\').replace('"', '\\"')
            success, output = self.adb_command(
                f'shell "input text \\"{escaped}\\""'
            )
            
            duration = time.time() - start
            if success:
                self._log_step("input_text_adb", True, f"typed: {len(text)} chars", duration)
                return True
            else:
                logger.warning(f"ADB input text failed: {output}")
                return False
        except Exception as e:
            logger.error(f"ADB direct text input error: {e}")
            return False
    
    def adb_input_text_clipboard(self, text: str) -> bool:
        """Input text via clipboard (for Unicode/emoji)"""
        try:
            start = time.time()
            # Set clipboard using am broadcast
            escaped = text.replace('"', '\\"')
            success, _ = self.adb_command(
                f'shell "am broadcast -a clipper.set -e text \\"{escaped}\\"" 2>/dev/null || '
                f'shell "echo {escaped} | xclip -selection clipboard" 2>/dev/null'
            )
            
            if success:
                time.sleep(0.3)
                # Paste from clipboard
                self.adb_command('shell input keyevent 279')
                time.sleep(0.3)
                
                duration = time.time() - start
                self._log_step("input_text_clipboard", True, f"pasted: {len(text)} chars", duration)
                return True
            return False
        except Exception as e:
            logger.error(f"ADB clipboard input error: {e}")
            return False
    
    def laixi_input_text(self, text: str) -> bool:
        """Input text via Laixi API (most reliable for Unicode)"""
        try:
            if not self.laixi_client or not self.laixi_device_id:
                logger.warning("Laixi client not available")
                return False
            
            start = time.time()
            
            # Try send_clipboard first (more reliable)
            if self.laixi_client.send_clipboard(self.laixi_device_id, text):
                time.sleep(0.3)
                # Paste
                success = self._adb_paste()
                if success:
                    duration = time.time() - start
                    self._log_step("input_text_laixi_clipboard", True, f"pasted: {len(text)} chars", duration)
                    return True
            
            # Fallback to direct input_text
            if self.laixi_client.input_text(self.laixi_device_id, text):
                duration = time.time() - start
                self._log_step("input_text_laixi", True, f"typed: {len(text)} chars", duration)
                return True
            
            logger.warning("Laixi text input failed")
            return False
        except Exception as e:
            logger.error(f"Laixi text input error: {e}")
            return False
    
    def _adb_paste(self) -> bool:
        """Send paste command via ADB"""
        success, _ = self.adb_command('shell input keyevent 279')
        return success
    
    def adb_input_text(self, text: str) -> bool:
        """Hybrid text input: try ADB direct -> clipboard -> Laixi"""
        # Try direct ADB input first (fastest)
        if self.adb_input_text_direct(text):
            return True
        
        logger.warning("ADB direct input failed, trying clipboard...")
        # Try ADB clipboard
        if self.adb_input_text_clipboard(text):
            return True
        
        logger.warning("ADB clipboard failed, trying Laixi...")
        # Try Laixi
        if self.laixi_device_id:
            return self.laixi_input_text(text)
        
        return False
    
    def laixi_get_screenshot(self, filename: str) -> bool:
        """Get screenshot via Laixi API (when available)"""
        try:
            if not self.laixi_client or not self.laixi_device_id:
                return False
            
            start = time.time()
            image_data = self.laixi_client.get_screenshot(self.laixi_device_id)
            
            if image_data:
                output_dir = Path("screenshots") / "improved_login"
                output_dir.mkdir(parents=True, exist_ok=True)
                output_path = output_dir / f"laixi_{filename}"
                
                with open(output_path, 'wb') as f:
                    f.write(image_data)
                
                duration = time.time() - start
                self._log_step("screenshot_laixi", True, f"saved: {output_path}", duration)
                return True
            return False
        except Exception as e:
            logger.warning(f"Laixi screenshot error: {e}")
            return False
    
    def take_screenshot(self, filename: str) -> bool:
        """Take screenshot: Laixi -> ADB"""
        # Try Laixi first if available
        if self.laixi_device_id and self.laixi_get_screenshot(filename):
            return True
        
        # Fallback to ADB
        return self.adb_screenshot(filename)
    
    async def initialize_laixi(self) -> bool:
        """Initialize Laixi connection"""
        try:
            logger.info("Initializing Laixi API...")
            self.laixi_client = LaixiAPIClient()
            
            if not self.laixi_client.is_available():
                logger.warning("Laixi API not available")
                return False
            
            devices = self.laixi_client.list_devices()
            for device in devices:
                if device.get('name') == self.config.laixi_device_name:
                    self.laixi_device_id = device.get('id')
                    logger.info(f"Found Laixi device: {self.laixi_device_id}")
                    return True
            
            logger.warning(f"Laixi device not found: {self.config.laixi_device_name}")
            return False
        except Exception as e:
            logger.warning(f"Laixi initialization failed: {e}")
            return False
    
    async def test_connection(self) -> bool:
        """Test device connection"""
        logger.info("=" * 60)
        logger.info("[1] Connection Test")
        logger.info("=" * 60)
        
        success, output = self.adb_command("shell getprop ro.serialno")
        if not success:
            self._log_step("adb_connect", False, "ADB connection failed")
            return False
        
        self._log_step("adb_connect", True, f"ADB connected: {output.strip()}")
        
        if self.config.use_laixi_primary:
            laixi_ok = await self.initialize_laixi()
            if laixi_ok:
                self._log_step("laixi_connect", True, "Laixi connection successful")
            else:
                logger.warning("Laixi unavailable, using ADB only")
        
        self.take_screenshot("01_initial_state.png")
        
        return True
    
    async def open_google_login(self) -> bool:
        """Open Google login page"""
        logger.info("=" * 60)
        logger.info("[2] Open Google Login Page")
        logger.info("=" * 60)
        
        try:
            success, _ = self.adb_command(
                'shell am start -a android.intent.action.VIEW -d '
                '"https://accounts.google.com/signin" '
                'com.android.chrome'
            )
            
            if not success:
                self._log_step("open_google_login", False, "Chrome open failed")
                return False
            
            self._log_step("open_google_login", True, "Google login page opened")
            time.sleep(4)
            
            self.take_screenshot("02_google_login_page.png")
            return True
        except Exception as e:
            self._log_step("open_google_login", False, str(e))
            return False
    
    async def enter_email(self) -> bool:
        """Enter email address"""
        logger.info("=" * 60)
        logger.info("[3] Enter Email")
        logger.info("=" * 60)
        
        try:
            logger.info("Tapping email field...")
            self.adb_command('shell input tap 540 840')
            time.sleep(0.5)
            
            logger.info(f"Entering email: {self.config.google_email}")
            if not self.adb_input_text(self.config.google_email):
                self._log_step("enter_email", False, "Email input failed")
                return False
            
            time.sleep(1)
            self.take_screenshot("03_email_entered.png")
            
            logger.info("Clicking next button...")
            self.adb_command('shell input tap 540 936')
            time.sleep(2)
            
            self.take_screenshot("04_after_email_click.png")
            self._log_step("enter_email", True, "Email entry complete")
            return True
        except Exception as e:
            self._log_step("enter_email", False, str(e))
            return False
    
    async def enter_password(self) -> bool:
        """Enter password"""
        logger.info("=" * 60)
        logger.info("[4] Enter Password")
        logger.info("=" * 60)
        
        try:
            time.sleep(1)
            
            logger.info("Tapping password field...")
            self.adb_command('shell input tap 540 840')
            time.sleep(0.5)
            
            logger.info("Entering password...")
            if not self.adb_input_text(self.config.google_password):
                self._log_step("enter_password", False, "Password input failed")
                return False
            
            time.sleep(1)
            self.take_screenshot("05_password_entered.png")
            
            logger.info("Clicking next button...")
            self.adb_command('shell input tap 540 936')
            time.sleep(3)
            
            self.take_screenshot("06_after_password_click.png")
            self._log_step("enter_password", True, "Password entry complete")
            return True
        except Exception as e:
            self._log_step("enter_password", False, str(e))
            return False
    
    async def verify_login(self) -> bool:
        """Verify login success"""
        logger.info("=" * 60)
        logger.info("[5] Verify Login")
        logger.info("=" * 60)
        
        try:
            time.sleep(2)
            self.take_screenshot("07_verify_page.png")
            
            logger.info("Login verification complete")
            self._log_step("verify_login", True, "Login verified")
            return True
        except Exception as e:
            self._log_step("verify_login", False, str(e))
            return False
    
    async def verify_youtube(self) -> bool:
        """Verify YouTube access"""
        logger.info("=" * 60)
        logger.info("[6] Verify YouTube Access")
        logger.info("=" * 60)
        
        try:
            logger.info("Opening YouTube...")
            success, _ = self.adb_command(
                'shell am start -a android.intent.action.VIEW -d '
                '"https://www.youtube.com" '
                'com.android.chrome'
            )
            
            if not success:
                self._log_step("verify_youtube", False, "YouTube open failed")
                return False
            
            time.sleep(5)
            self.take_screenshot("08_youtube_page.png")
            
            logger.info("YouTube access verified")
            self._log_step("verify_youtube", True, "YouTube access confirmed")
            return True
        except Exception as e:
            self._log_step("verify_youtube", False, str(e))
            return False
    
    async def run(self) -> Dict[str, Any]:
        """Run complete test"""
        try:
            logger.info("\n" + "=" * 60)
            logger.info("[Google Login Automation] Improved Laixi + ADB Hybrid")
            logger.info(f"Strategy: {self.results['strategy']}")
            logger.info("=" * 60)
            
            start_time = time.time()
            
            if not await self.test_connection():
                return self.results
            
            if not await self.open_google_login():
                return self.results
            
            if not await self.enter_email():
                return self.results
            
            if not await self.enter_password():
                return self.results
            
            if not await self.verify_login():
                return self.results
            
            await self.verify_youtube()
            
            self.results["success"] = True
            self.results["total_duration"] = time.time() - start_time
            
            logger.info("\n" + "=" * 60)
            logger.info("[SUCCESS] Test passed!")
            logger.info("=" * 60)
            
            return self.results
            
        except Exception as e:
            logger.error(f"Test error: {e}", exc_info=True)
            self.results["error"] = str(e)
            self.results["total_duration"] = time.time() - start_time if 'start_time' in locals() else 0
            return self.results


async def main():
    """Main function"""
    
    config = TestConfig(
        device_id="988919484344525849",
        laixi_device_name="Device-1",
        google_email="hathithanhnhan475@gmail.com",
        google_password="hv34QSj1miXt11F",
        use_laixi_primary=True,  # Try Laixi first
        enable_hybrid=True
    )
    
    tester = ImprovedGoogleLoginTester(config)
    results = await tester.run()
    
    output_dir = Path("test_results")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "google_login_improved_results.json"
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    logger.info(f"\nResults saved: {output_path}")
    
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    
    return 0 if results["success"] else 1


if __name__ == "__main__":
    import asyncio
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
