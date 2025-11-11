"""
Natural Google Login System - Bot Detection Evasion
구글 봇 탐지 회피를 위한 자연스러운 로그인 시스템

Problem Solved:
- Direct access to accounts.google.com triggers ERR_CONNECTION_CLOSED
- Google flags direct login page access as suspicious bot behavior
- Browser data wipe immediately before login increases suspicion

Solution:
- Navigate to www.google.com first (natural entry point)
- Click "Sign in" button (mimics human behavior)
- This creates proper referrer chain: google.com → accounts.google.com
- Builds cookies and session before authentication

Success Pattern:
    www.google.com → Sign In Button → accounts.google.com → Email → Password

This approach reduces bot detection by:
1. Natural navigation flow (human-like)
2. Proper HTTP referrer chain
3. Cookie generation before login
4. Avoiding direct authentication page access
"""

from __future__ import annotations
import time
import subprocess
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional, Tuple, List
from dataclasses import dataclass

from adapters.app_logger import AppLogger


@dataclass
class GoogleAccount:
    """Google account credentials"""
    email: str
    password: str
    recovery_email: Optional[str] = None
    phone: Optional[str] = None


class NaturalGoogleLogin:
    """
    Natural Google login automation that avoids bot detection

    Key Features:
    - Natural navigation flow (google.com → sign in → accounts.google.com)
    - UI Automator-based element detection (no hardcoded coordinates)
    - Multiple selector fallback chains for reliability
    - Random delays to mimic human behavior
    - Detailed logging for debugging
    """

    def __init__(self, device_id: str, logger: AppLogger):
        self.device_id = device_id
        self.logger = logger
        self.adb_path = self._find_adb_path()
        self.screenshot_dir = Path("./screenshots/debug")
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        self.ui_dump_dir = Path("./ui_dumps")
        self.ui_dump_dir.mkdir(exist_ok=True)
        
        # Phase 1: Verify device standardization (soft check)
        self.verify_device_standardization()

    def _find_adb_path(self) -> str:
        """Find ADB executable path"""
        # Prefer Laixi installation
        laixi_adb = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        if Path(laixi_adb).exists():
            return laixi_adb
        return "adb"  # Use system PATH

    def _adb(self, *args, timeout: int = 30) -> subprocess.CompletedProcess:
        """Execute ADB command"""
        cmd = [self.adb_path, "-s", self.device_id, *args]
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )

    def _shell(self, command: str, timeout: int = 30) -> subprocess.CompletedProcess:
        """Execute ADB shell command"""
        return self._adb("shell", command, timeout=timeout)

    def take_screenshot(self, name: str) -> Optional[Path]:
        """Take screenshot for debugging"""
        try:
            screenshot_path = self.screenshot_dir / f"{name}_{self.device_id}.png"
            self._shell(f"screencap /sdcard/{name}.png")
            self._adb("pull", f"/sdcard/{name}.png", str(screenshot_path))
            self.logger.debug(f"Screenshot saved: {screenshot_path}")
            return screenshot_path
        except Exception as e:
            self.logger.error(f"Screenshot failed: {e}")
            return None

    def dump_ui(self, name: str) -> Optional[Path]:
        """Dump UI hierarchy for element detection"""
        try:
            ui_path = self.ui_dump_dir / f"{name}_{self.device_id}.xml"
            self._shell("uiautomator dump /sdcard/ui.xml")
            self._adb("pull", "/sdcard/ui.xml", str(ui_path))
            self.logger.debug(f"UI dump saved: {ui_path}")
            return ui_path
        except Exception as e:
            self.logger.error(f"UI dump failed: {e}")
            return None

    def find_element_by_selectors(
        self, 
        selectors: list[str],
        retry_count: int = 3,
        retry_delay: float = 1.0
    ) -> tuple | None:
        """
        Find UI element by trying multiple selectors with retry logic
        
        Phase 3 Enhancement: Added retry logic for slow page loads
        
        Args:
            selectors: List of selector strings to try
            retry_count: Number of retry attempts if element not found
            retry_delay: Seconds to wait between retries
            
        Returns:
            Tuple[x, y] coordinates if found, None if not found after all retries
            
        Example:
            coords = self.find_element_by_selectors(
                ["resource-id='identifierId'", "text='Email'"],
                retry_count=3,
                retry_delay=1.5
            )
        """
        for attempt in range(retry_count):
            # Dump UI hierarchy
            ui_file = self.dump_ui(f"search_attempt_{attempt + 1}")
            
            if not ui_file or not Path(ui_file).exists():
                self.logger.warning(f"⚠️ UI dump failed (attempt {attempt + 1}/{retry_count})")
                if attempt < retry_count - 1:
                    time.sleep(retry_delay * (attempt + 1))  # Exponential backoff
                continue
            
            # Parse XML
            try:
                tree = ET.parse(ui_file)
                root = tree.getroot()
            except Exception as e:
                self.logger.warning(f"⚠️ Failed to parse UI XML: {e}")
                if attempt < retry_count - 1:
                    time.sleep(retry_delay * (attempt + 1))
                continue
            
            # Try each selector
            for selector in selectors:
                element = self._find_element_by_selector(root, selector)
                if element is not None:
                    coords = self._extract_coordinates(element)
                    if coords:
                        self.logger.log(f"✅ Element found on attempt {attempt + 1}: {selector} → {coords}")
                        return coords
            
            # Not found in this attempt
            if attempt < retry_count - 1:
                self.logger.log(f"🔄 Element not found (attempt {attempt + 1}/{retry_count}), retrying in {retry_delay * (attempt + 1):.1f}s...")
                time.sleep(retry_delay * (attempt + 1))  # Exponential backoff: 1s, 2s, 3s
        
        # All attempts failed
        self.logger.warning(f"❌ Element not found after {retry_count} attempts")
        self.logger.warning(f"   Tried selectors: {selectors}")
        return None

    def _find_element_by_selector(self, root: ET.Element, selector: str) -> Optional[ET.Element]:
        """Find element in XML tree by selector string"""
        try:
            # Parse selector (simple implementation)
            if "text=" in selector:
                text_value = selector.split("text=")[1].strip("'\"")
                for elem in root.iter():
                    if elem.get("text") == text_value:
                        return elem

            elif "resource-id=" in selector:
                id_value = selector.split("resource-id=")[1].strip("'\"")
                for elem in root.iter():
                    if elem.get("resource-id") == id_value:
                        return elem

            elif "content-desc=" in selector:
                desc_value = selector.split("content-desc=")[1].strip("'\"")
                for elem in root.iter():
                    if elem.get("content-desc") == desc_value:
                        return elem

            elif "class=" in selector:
                class_value = selector.split("class=")[1].strip("'\"")
                for elem in root.iter():
                    if elem.get("class") == class_value:
                        return elem

            return None

        except Exception as e:
            self.logger.debug(f"Selector parsing error: {e}")
            return None

    def _extract_coordinates(self, element: ET.Element) -> Optional[Tuple[int, int]]:
        """Extract center coordinates from element bounds"""
        try:
            bounds = element.get("bounds")
            if not bounds:
                return None

            # Parse bounds: "[x1,y1][x2,y2]"
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
            if not match:
                return None

            x1, y1, x2, y2 = map(int, match.groups())
            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2

            return (center_x, center_y)

        except Exception as e:
            self.logger.debug(f"Coordinate extraction error: {e}")
            return None

    def tap(self, x: int, y: int, wait: float = 1.0):
        """Tap screen at coordinates"""
        self._shell(f"input tap {x} {y}")
        time.sleep(wait)

    def input_text(self, text: str, use_clipboard: bool = True):
        """
        Input text via clipboard or direct method

        Args:
            text: Text to input
            use_clipboard: Use clipboard for special chars and long text
        """
        if use_clipboard or len(text) > 50 or any(c in text for c in ['@', '!', '#', '$', '%', '&']):
            self._input_via_clipboard(text)
        else:
            escaped = text.replace(' ', '%s')
            self._shell(f"input text '{escaped}'")

    def _input_via_clipboard(self, text: str):
        """Input text via clipboard (safer for special characters)"""
        # Copy to clipboard
        self._shell(f'am broadcast -a clipper.set -e text "{text}"')
        time.sleep(0.3)

        # Select all (Ctrl+A)
        self._shell("input keyevent KEYCODE_CTRL_LEFT")
        self._shell("input keyevent KEYCODE_A")
        self._shell("input keyevent KEYCODE_CTRL_LEFT")
        time.sleep(0.2)

        # Paste (Ctrl+V)
        self._shell("input keyevent KEYCODE_CTRL_LEFT")
        self._shell("input keyevent KEYCODE_V")
        self._shell("input keyevent KEYCODE_CTRL_LEFT")
        time.sleep(0.3)

    def press_key(self, keycode: str, wait: float = 0.5):
        """Press key"""
        self._shell(f"input keyevent {keycode}")
        time.sleep(wait)

    # ========== Phase 1: Dynamic Coordinate System ==========

    def get_screen_dimensions(self) -> Tuple[int, int]:
        """
        Get device screen dimensions from ADB
        
        Returns:
            Tuple[width, height] in pixels
            
        Example:
            (1080, 2220) for Full HD+ display
        """
        try:
            result = self._shell("wm size")
            # Output example: "Physical size: 1080x2220"
            
            if "Physical size:" in result.stdout:
                size_str = result.stdout.split("Physical size:")[-1].strip()
                width, height = map(int, size_str.split('x'))
                self.logger.log(f"📐 Screen dimensions: {width}x{height}")
                return (width, height)
            else:
                self.logger.warning("⚠️ Could not parse screen size, using default 1080x2220")
                return (1080, 2220)  # Default for Samsung Galaxy S8+
                
        except Exception as e:
            self.logger.error(f"❌ Failed to get screen dimensions: {e}")
            return (1080, 2220)  # Safe default

    def calculate_fallback_coords(self, position: str) -> Tuple[int, int]:
        """
        Calculate fallback coordinates based on screen size ratios
        
        This ensures coordinates work across different device screen sizes
        by using percentage-based positioning instead of hardcoded pixels.
        
        Args:
            position: Logical position name
            
        Supported positions:
            - "signin_button": Top-right sign in button (63% right, 14.5% from top)
            - "email_field": Center email input field (50% center, 27% from top)
            - "email_next_button": Next button after email (50% center, 63% from top)
            - "password_field": Center password field (50% center, 30% from top)
            - "password_next_button": Next button after password (50% center, 65% from top)
            - "page_center": Exact screen center (50%, 50%)
            
        Returns:
            Tuple[x, y] coordinates in pixels
            
        Example:
            On 1080x1752 screen:
            - signin_button → (680, 254)
            - email_field → (540, 473)
        """
        width, height = self.get_screen_dimensions()
        
        # Position ratios (x_ratio, y_ratio) - Updated based on actual UI analysis
        position_map = {
            "signin_button": (0.63, 0.145),  # Updated: 로그인 버튼 실제 위치 반영
            "email_field": (0.50, 0.27),
            "email_next_button": (0.50, 0.63),
            "password_field": (0.50, 0.30),
            "password_next_button": (0.50, 0.65),
            "page_center": (0.50, 0.50),
        }
        
        if position not in position_map:
            self.logger.warning(f"⚠️ Unknown position '{position}', using page_center")
            position = "page_center"
        
        x_ratio, y_ratio = position_map[position]
        x = int(width * x_ratio)
        y = int(height * y_ratio)
        
        self.logger.log(f"📍 {position} → ({x}, {y}) on {width}x{height} screen")
        return (x, y)

    def verify_device_standardization(self) -> bool:
        """
        Verify that device has been standardized via device_standardization.py
        
        Checks:
            - Locale is en_US (for consistent UI text)
            - Auto-rotation is disabled (for stable coordinates)
            - Portrait orientation
            
        Returns:
            True if device is properly standardized
            
        Note:
            This is a soft check - warns if not standardized but doesn't fail.
            Run src/setup/device_standardization.py --all --reboot to standardize.
        """
        try:
            self.logger.log("🔍 Verifying device standardization...")
            
            # Check locale
            locale_result = self._shell("getprop persist.sys.locale")
            current_locale = locale_result.stdout.strip()
            
            if not current_locale.startswith("en"):
                self.logger.warning(f"⚠️ Locale is {current_locale}, recommended: en_US")
                self.logger.warning("   Run: src/setup/device_standardization.py --all")
                return False
            
            # Check auto-rotation
            rotation_result = self._shell("settings get system accelerometer_rotation")
            auto_rotation = rotation_result.stdout.strip()
            
            if auto_rotation != "0":
                self.logger.warning(f"⚠️ Auto-rotation is ON, recommended: OFF")
                self.logger.warning("   Run: src/setup/device_standardization.py --all")
                return False
            
            self.logger.log("✅ Device standardization verified")
            return True
            
        except Exception as e:
            self.logger.warning(f"⚠️ Could not verify standardization: {e}")
            return False

    # ========== Phase 2: Page Load Detection ==========

    def wait_for_page_load(
        self, 
        expected_indicators: list[str],
        max_wait: float = 10.0,
        check_interval: float = 0.5
    ) -> bool:
        """
        Wait for page to load by checking for expected UI elements
        
        This replaces fixed time.sleep() with dynamic checking.
        Returns as soon as expected elements appear (early exit)
        or after max_wait timeout.
        
        Args:
            expected_indicators: List of UI element identifiers to wait for
                Examples: ["identifierId", "password", "Sign in", "로그인"]
            max_wait: Maximum seconds to wait before timeout
            check_interval: Seconds between each UI dump check
            
        Returns:
            True if expected elements found, False if timeout
            
        Example:
            # Wait for email page to load
            self.wait_for_page_load(["identifierId", "Email or phone"])
            
            # Wait for password page to load  
            self.wait_for_page_load(["password", "Enter your password"])
        """
        start_time = time.time()
        attempt = 0
        
        self.logger.log(f"⏳ Waiting for page load (max {max_wait}s)...")
        self.logger.log(f"   Looking for: {expected_indicators}")
        
        while time.time() - start_time < max_wait:
            attempt += 1
            elapsed = time.time() - start_time
            
            # Dump UI and check for expected elements
            ui_file = self.dump_ui(f"page_load_check_{attempt}")
            
            if ui_file and Path(ui_file).exists():
                try:
                    with open(ui_file, 'r', encoding='utf-8') as f:
                        ui_content = f.read()
                    
                    # Check if any expected indicator is present
                    for indicator in expected_indicators:
                        if indicator in ui_content:
                            self.logger.log(f"✅ Page loaded! Found '{indicator}' after {elapsed:.1f}s (attempt {attempt})")
                            return True
                            
                except Exception as e:
                    self.logger.warning(f"⚠️ Failed to read UI dump: {e}")
            
            # Wait before next check
            if time.time() - start_time < max_wait:
                time.sleep(check_interval)
        
        # Timeout
        self.logger.warning(f"⏱️ Page load timeout after {max_wait}s ({attempt} attempts)")
        return False

    # ========== Phase 4: Enhanced Login Verification ==========

    def detect_2fa_challenge(self) -> str | None:
        """
        Detect if 2FA verification challenge is present
        
        Returns:
            "SMS_CODE" - SMS verification code required
            "AUTHENTICATOR" - Authenticator app required
            "EMAIL_VERIFY" - Email verification required
            "PHONE_VERIFY" - Phone number verification required
            None - No 2FA challenge detected
            
        Example:
            challenge_type = self.detect_2fa_challenge()
            if challenge_type:
                print(f"2FA required: {challenge_type}")
        """
        try:
            ui_file = self.dump_ui("2fa_detection")
            
            if not ui_file or not Path(ui_file).exists():
                return None
            
            with open(ui_file, 'r', encoding='utf-8') as f:
                ui_content = f.read()
            
            # 2FA indicators
            sms_indicators = [
                "Enter the code",
                "인증 코드 입력",
                "verification code",
                "확인 코드",
                "G-",  # Google verification codes start with G-
            ]
            
            authenticator_indicators = [
                "Authenticator",
                "Google Authenticator",
                "인증 앱",
                "2-Step Verification",
                "2단계 인증",
            ]
            
            email_indicators = [
                "check your email",
                "이메일 확인",
                "sent to your email",
            ]
            
            phone_indicators = [
                "phone number",
                "전화번호",
                "mobile device",
            ]
            
            # Check for each type
            if any(ind in ui_content for ind in sms_indicators):
                self.logger.warning("🔐 2FA Challenge detected: SMS_CODE")
                return "SMS_CODE"
            
            if any(ind in ui_content for ind in authenticator_indicators):
                self.logger.warning("🔐 2FA Challenge detected: AUTHENTICATOR")
                return "AUTHENTICATOR"
            
            if any(ind in ui_content for ind in email_indicators):
                self.logger.warning("🔐 2FA Challenge detected: EMAIL_VERIFY")
                return "EMAIL_VERIFY"
            
            if any(ind in ui_content for ind in phone_indicators):
                self.logger.warning("🔐 2FA Challenge detected: PHONE_VERIFY")
                return "PHONE_VERIFY"
            
            return None
            
        except Exception as e:
            self.logger.warning(f"⚠️ Error detecting 2FA: {e}")
            return None

    def open_browser(self, url: str) -> bool:
        """Open URL in Samsung Internet browser"""
        try:
            self.logger.info(f"Opening browser: {url}")
            self._shell(f'am start -a android.intent.action.VIEW -d "{url}" com.sec.android.app.sbrowser')
            time.sleep(3)
            return True
        except Exception as e:
            self.logger.error(f"Browser open failed: {e}")
            return False

    def clear_browser_data(self) -> bool:
        """Clear browser data (logout)"""
        try:
            self.logger.info("Clearing browser data...")
            self._shell("pm clear com.sec.android.app.sbrowser")
            time.sleep(2)
            return True
        except Exception as e:
            self.logger.error(f"Browser data clear failed: {e}")
            return False

    # ============================================================
    # Natural Login Flow Implementation
    # ============================================================

    def natural_google_login(self, account: GoogleAccount, max_retries: int = 3, progress_callback=None) -> dict:
        """
        Natural Google login flow that avoids bot detection

        Flow:
        1. Navigate to www.google.com (natural entry point)
        2. Find and click "Sign in" button
        3. This naturally redirects to accounts.google.com
        4. Enter email
        5. Enter password
        6. Verify login success

        Args:
            account: Google account credentials
            max_retries: Maximum retry attempts
            progress_callback: Optional callback(step: str, progress: int) for UI updates

        Returns:
            dict: Login result with keys:
                - "success" (bool): True if login successful
                - "status" (str): "SUCCESS" | "PARTIAL" | "CHALLENGE_2FA" | "FAILED"
                - "message" (str): Human-readable result message
        """
        self.logger.info("=" * 80)
        self.logger.info(f"Natural Google Login: {account.email}")
        self.logger.info("Using human-like navigation to avoid bot detection")
        self.logger.info("=" * 80)

        for attempt in range(max_retries):
            try:
                self.logger.info(f"\n[Attempt {attempt + 1}/{max_retries}]")

                # Step 1: Navigate to Google main page (natural entry)
                if progress_callback:
                    progress_callback("Step 1/5: Navigate to www.google.com", 0)
                if not self._step1_navigate_to_google():
                    continue
                if progress_callback:
                    progress_callback("Step 1/5: Google main page loaded", 20)

                # Step 2: Click "Sign in" button
                if progress_callback:
                    progress_callback("Step 2/5: Click Sign In button", 20)
                if not self._step2_click_signin_button():
                    continue
                if progress_callback:
                    progress_callback("Step 2/5: Navigated to accounts.google.com", 40)

                # Step 3: Enter email
                if progress_callback:
                    progress_callback("Step 3/5: Enter email", 40)
                if not self._step3_enter_email(account.email):
                    continue
                if progress_callback:
                    progress_callback("Step 3/5: Email submitted", 60)

                # Step 4: Enter password
                if progress_callback:
                    progress_callback("Step 4/5: Enter password", 60)
                if not self._step4_enter_password(account.password):
                    continue
                if progress_callback:
                    progress_callback("Step 4/5: Password submitted", 80)

                # Step 5: Verify login (Phase 4: Enhanced multi-stage verification)
                if progress_callback:
                    progress_callback("Step 5/5: Verify login", 80)
                    
                login_status = self._step5_verify_login()  # Returns string: SUCCESS/PARTIAL/CHALLENGE_2FA/FAILED
                
                # Handle different login statuses
                if login_status == "SUCCESS":
                    if progress_callback:
                        progress_callback("Step 5/5: Login successful!", 100)
                    self.logger.info("\n" + "=" * 80)
                    self.logger.info("✅ SUCCESS: Google login completed!")
                    self.logger.info("=" * 80)
                    return {
                        "success": True,
                        "status": "SUCCESS",
                        "message": "Login successful, YouTube access confirmed"
                    }
                    
                elif login_status == "PARTIAL":
                    if progress_callback:
                        progress_callback("Step 5/5: Login partial (YouTube failed)", 90)
                    self.logger.warning("\n" + "=" * 80)
                    self.logger.warning("⚠️ PARTIAL: Login succeeded but YouTube access failed")
                    self.logger.warning("=" * 80)
                    return {
                        "success": True,  # Google login succeeded
                        "status": "PARTIAL",
                        "message": "Login successful but YouTube access failed"
                    }
                    
                elif login_status == "CHALLENGE_2FA":
                    if progress_callback:
                        progress_callback("Step 5/5: 2FA challenge detected", 85)
                    self.logger.warning("\n" + "=" * 80)
                    self.logger.warning("🔐 CHALLENGE_2FA: Manual intervention required")
                    self.logger.warning("=" * 80)
                    return {
                        "success": False,
                        "status": "CHALLENGE_2FA",
                        "message": "2FA verification required - manual intervention needed"
                    }
                    
                else:  # "FAILED"
                    self.logger.error("\n" + "=" * 80)
                    self.logger.error("❌ FAILED: Login verification failed")
                    self.logger.error("=" * 80)
                    # Continue to retry if attempts remain
                    if attempt < max_retries - 1:
                        continue

            except Exception as e:
                self.logger.error(f"Login attempt {attempt + 1} failed: {e}")

            if attempt < max_retries - 1:
                self.logger.info(f"\nRetrying in 3 seconds...")
                time.sleep(3)

        # All retries exhausted
        self.logger.error("\n" + "=" * 80)
        self.logger.error("❌ FAILED: Google login failed after all retries")
        self.logger.error("=" * 80)
        return {
            "success": False,
            "status": "FAILED",
            "message": f"Login failed after {max_retries} attempts"
        }

    def _step1_navigate_to_google(self) -> bool:
        """Step 1: Navigate to Google main page (natural entry point)"""
        try:
            self.logger.info("\n[Step 1/5] Navigating to www.google.com...")
            self.logger.info("  Why: Natural entry point, not suspicious like direct accounts.google.com")

            if not self.open_browser("https://www.google.com"):
                return False

            # Phase 2: Dynamic page load waiting instead of fixed time.sleep(3)
            self.wait_for_page_load(
                expected_indicators=["Sign in", "로그인", "Gmail", "Images"],
                max_wait=10.0
            )
            
            self.take_screenshot("step1_google_main")
            self.dump_ui("step1_google_main")

            self.logger.info("  OK: Google main page loaded")
            return True

        except Exception as e:
            self.logger.error(f"  ERROR: Failed to navigate to Google: {e}")
            return False

    def _step2_click_signin_button(self) -> bool:
        """Step 2: Find and click "Sign in" button"""
        try:
            self.logger.info("\n[Step 2/5] Finding and clicking 'Sign in' button...")
            self.logger.info("  Why: Mimics human behavior, creates proper referrer chain")

            # Multiple selectors for "Sign in" button (Korean and English)
            signin_selectors = [
                "text='로그인'",
                "text='Sign in'",
                "text='SIGN IN'",
                "content-desc='로그인'",
                "content-desc='Sign in'",
                "text='Gmail'",  # Sometimes Gmail link works
            ]

            signin_coords = self.find_element_by_selectors(signin_selectors)

            if signin_coords:
                self.logger.info(f"  OK: Sign in button found at {signin_coords}")
                self.tap(*signin_coords, wait=3)
            else:
                # Phase 1: Dynamic fallback coordinates instead of hardcoded (950, 180)
                self.logger.warning("  WARNING: Sign in button not found via UI, using dynamic fallback")
                fallback_coords = self.calculate_fallback_coords("signin_button")
                self.tap(*fallback_coords, wait=3)

            self.take_screenshot("step2_clicked_signin")
            self.dump_ui("step2_after_signin_click")

            # Wait for redirect to accounts.google.com
            time.sleep(3)

            self.logger.info("  OK: Sign in button clicked, redirecting to accounts page")
            return True

        except Exception as e:
            self.logger.error(f"  ERROR: Failed to click sign in: {e}")
            return False

    def _step3_enter_email(self, email: str) -> bool:
        """Step 3: Enter email address"""
        try:
            self.logger.info(f"\n[Step 3/5] Entering email: {email}")

            # Phase 2: Dynamic page load waiting instead of time.sleep(2)
            self.wait_for_page_load(
                expected_indicators=["identifierId", "Email or phone", "이메일"],
                max_wait=8.0
            )
            
            self.dump_ui("step3_email_page")

            # Find email input field
            email_selectors = [
                "resource-id='identifierId'",  # Standard Google email field ID
                "text='Email or phone'",
                "text='이메일 또는 휴대전화'",
                "class='android.widget.EditText'",
            ]

            email_coords = self.find_element_by_selectors(email_selectors)

            if email_coords:
                self.logger.info(f"  OK: Email field found at {email_coords}")
                self.tap(*email_coords, wait=1.0)
            else:
                # Phase 1: Dynamic fallback coordinates
                self.logger.warning("  WARNING: Email field not found, using dynamic fallback")
                fallback_coords = self.calculate_fallback_coords("email_field")
                self.tap(*fallback_coords, wait=1.0)

            # Input email
            self.input_text(email, use_clipboard=True)
            time.sleep(1)

            self.take_screenshot("step3_email_entered")

            # Click "Next" button
            next_selectors = [
                "text='Next'",
                "text='다음'",
                "resource-id='identifierNext'",
            ]

            next_coords = self.find_element_by_selectors(next_selectors)

            if next_coords:
                self.logger.info(f"  OK: Next button found at {next_coords}")
                self.tap(*next_coords, wait=3)
            else:
                # Phase 1: Dynamic fallback coordinates
                self.logger.warning("  WARNING: Next button not found, using dynamic fallback")
                fallback_coords = self.calculate_fallback_coords("email_next_button")
                self.tap(*fallback_coords, wait=1.0)

            # Also try Enter key
            self.press_key("KEYCODE_ENTER", wait=3)

            self.logger.info("  OK: Email entered and submitted")
            return True

        except Exception as e:
            self.logger.error(f"  ERROR: Failed to enter email: {e}")
            return False

    def _step4_enter_password(self, password: str) -> bool:
        """Step 4: Enter password"""
        try:
            self.logger.info(f"\n[Step 4/5] Entering password...")

            # Phase 2: Dynamic page load waiting instead of time.sleep(2)
            self.wait_for_page_load(
                expected_indicators=["password", "Enter your password", "비밀번호"],
                max_wait=8.0
            )
            
            self.dump_ui("step4_password_page")

            # Find password input field
            password_selectors = [
                "resource-id='password'",
                "text='Enter your password'",
                "text='비밀번호 입력'",
                "class='android.widget.EditText'",
            ]

            password_coords = self.find_element_by_selectors(password_selectors)

            if password_coords:
                self.logger.info(f"  OK: Password field found at {password_coords}")
                self.tap(*password_coords, wait=1.0)
            else:
                # Phase 1: Dynamic fallback coordinates
                self.logger.warning("  WARNING: Password field not found, using dynamic fallback")
                fallback_coords = self.calculate_fallback_coords("password_field")
                self.tap(*fallback_coords, wait=1.0)

            # Input password
            self.input_text(password, use_clipboard=True)
            time.sleep(1)

            self.take_screenshot("step4_password_entered")

            # Click "Next" or "Sign in" button
            submit_selectors = [
                "text='Next'",
                "text='다음'",
                "text='Sign in'",
                "text='로그인'",
                "resource-id='passwordNext'",
            ]

            submit_coords = self.find_element_by_selectors(submit_selectors)

            if submit_coords:
                self.logger.info(f"  OK: Submit button found at {submit_coords}")
                self.tap(*submit_coords, wait=3)
            else:
                # Phase 1: Dynamic fallback coordinates
                self.logger.warning("  WARNING: Submit button not found, using dynamic fallback")
                fallback_coords = self.calculate_fallback_coords("password_next_button")
                self.tap(*fallback_coords, wait=1.0)

            # Also try Enter key
            self.press_key("KEYCODE_ENTER", wait=3)

            self.logger.info("  OK: Password entered and submitted")
            return True

        except Exception as e:
            self.logger.error(f"  ERROR: Failed to enter password: {e}")
            return False

    def _step5_verify_login(self) -> str:
        """Step 5: Verify login success with multi-stage detection
        
        Phase 4 Enhancement: Multi-stage verification
        
        Returns:
            "SUCCESS" - Login completed successfully
            "PARTIAL" - Login succeeded but YouTube access failed
            "CHALLENGE_2FA" - 2FA verification required
            "FAILED" - Login failed (wrong credentials, blocked account, etc.)
        """
        try:
            self.logger.info(f"\n[Step 5/5] Verifying login success (multi-stage)...")
            
            # Give page time to settle
            if not self.wait_for_page_load(
                ["myaccount", "youtube", "Google Account", "계정"],
                max_wait=5.0
            ):
                self.logger.warning("  ⏱️ Page load timeout, proceeding with verification...")
            
            self.take_screenshot("step5_verify_login")
            
            # ============================================================
            # STAGE 1: Check for failure indicators (highest priority)
            # ============================================================
            self.logger.info("  🔍 Stage 1/4: Checking for failure indicators...")
            
            ui_file = self.dump_ui("verify_stage1_failures")
            if ui_file and Path(ui_file).exists():
                with open(ui_file, 'r', encoding='utf-8') as f:
                    ui_content = f.read()
                
                # Critical failure indicators
                failure_indicators = [
                    # Wrong credentials
                    "Couldn't sign you in",
                    "Wrong password",
                    "incorrect password",
                    "비밀번호가 잘못",
                    "로그인할 수 없습니다",
                    
                    # Account issues
                    "This account has been disabled",
                    "계정이 사용 중지",
                    "Account suspended",
                    "Too many failed attempts",
                    "시도 횟수 초과",
                    
                    # Still on login pages
                    "identifierId",  # Email field
                    "password-field",  # Password field
                    "signin/v2/challenge/password",  # Password challenge URL
                ]
                
                for indicator in failure_indicators:
                    if indicator in ui_content:
                        self.logger.error(f"  ❌ Login FAILED: Found '{indicator}'")
                        return "FAILED"
                
                self.logger.log("  ✅ Stage 1 passed: No failure indicators")
            
            # ============================================================
            # STAGE 2: Check for 2FA challenges
            # ============================================================
            self.logger.info("  🔍 Stage 2/4: Checking for 2FA challenges...")
            
            challenge_type = self.detect_2fa_challenge()
            if challenge_type:
                self.logger.warning(f"  🔐 2FA Challenge detected: {challenge_type}")
                self.logger.info("  ℹ️ Manual intervention required for 2FA verification")
                return "CHALLENGE_2FA"
            
            self.logger.log("  ✅ Stage 2 passed: No 2FA challenge")
            
            # ============================================================
            # STAGE 3: Check for success indicators
            # ============================================================
            self.logger.info("  🔍 Stage 3/4: Checking for success indicators...")
            
            ui_file = self.dump_ui("verify_stage3_success")
            if ui_file and Path(ui_file).exists():
                with open(ui_file, 'r', encoding='utf-8') as f:
                    ui_content = f.read()
                
                # Strong success indicators
                success_indicators = [
                    "myaccount.google.com",
                    "Google Account",
                    "Manage your Google Account",
                    "계정 관리",
                    "Privacy & personalization",
                    "개인정보 보호",
                ]
                
                for indicator in success_indicators:
                    if indicator in ui_content:
                        self.logger.log(f"  ✅ Success indicator found: '{indicator}'")
                        success_confirmed = True
                        break
                else:
                    success_confirmed = False
                    self.logger.warning("  ⚠️ No strong success indicators, proceeding to functional test...")
            else:
                success_confirmed = False
            
            # ============================================================
            # STAGE 4: Functional test - YouTube access
            # ============================================================
            self.logger.info("  🔍 Stage 4/4: Functional test (YouTube access)...")
            
            self.open_browser("https://www.youtube.com")
            if not self.wait_for_page_load(
                ["YouTube", "Home", "Subscriptions", "구독"],
                max_wait=10.0
            ):
                self.logger.warning("  ⚠️ YouTube page load timeout")
                if success_confirmed:
                    # Login succeeded but YouTube failed
                    self.logger.warning("  ⚠️ Login SUCCESS but YouTube access PARTIAL")
                    return "PARTIAL"
                else:
                    # Both checks failed
                    self.logger.error("  ❌ Login verification FAILED")
                    return "FAILED"
            
            self.take_screenshot("step5_youtube_check")
            
            # Check YouTube UI for logged-in state
            ui_file = self.dump_ui("verify_youtube_state")
            if ui_file and Path(ui_file).exists():
                with open(ui_file, 'r', encoding='utf-8') as f:
                    youtube_content = f.read()
                
                # Check for logged-in YouTube indicators
                youtube_logged_in = any([
                    "Account" in youtube_content,
                    "계정" in youtube_content,
                    "Channel" in youtube_content,
                    "채널" in youtube_content,
                ])
                
                if youtube_logged_in:
                    self.logger.info("  ✅ YouTube logged-in state confirmed")
                    self.logger.info("  🎉 ALL STAGES PASSED: Login SUCCESS")
                    return "SUCCESS"
                else:
                    self.logger.warning("  ⚠️ YouTube shows logged-out state")
                    if success_confirmed:
                        return "PARTIAL"
                    else:
                        return "FAILED"
            
            # Default: If we reached here with success confirmed
            if success_confirmed:
                self.logger.info("  ✅ Login SUCCESS (success indicators present)")
                return "SUCCESS"
            else:
                self.logger.warning("  ⚠️ Verification inconclusive, marking as PARTIAL")
                return "PARTIAL"
        
        except Exception as e:
            self.logger.error(f"  ❌ Login verification error: {e}")
            import traceback
            traceback.print_exc()
            return "FAILED"


# ============================================================
# Test and Usage Examples
# ============================================================

def test_natural_login():
    """Test natural Google login"""
    from adapters.app_logger import AppLogger

    logger = AppLogger()

    # First device (replace with actual device ID)
    device_id = "988919484344525849"

    login_system = NaturalGoogleLogin(device_id, logger)

    # Test account (use environment variables or config file in production)
    test_account = GoogleAccount(
        email="your_test_email@gmail.com",  # Replace with real email
        password="your_password"             # Replace with real password
    )

    print("=" * 80)
    print("NATURAL GOOGLE LOGIN TEST")
    print("Bot Detection Evasion: google.com → Sign In → accounts.google.com")
    print("=" * 80)

    # Optional: Clear browser data first
    # login_system.clear_browser_data()

    # Perform natural login
    success = login_system.natural_google_login(test_account)

    if success:
        print("\n" + "=" * 80)
        print("SUCCESS: Login completed!")
        print("=" * 80)

        # Now you can navigate to YouTube and perform actions
        login_system.open_browser("https://www.youtube.com")

    else:
        print("\n" + "=" * 80)
        print("FAILURE: Login failed")
        print("Check logs and screenshots in ./screenshots/debug/")
        print("Check UI dumps in ./ui_dumps/")
        print("=" * 80)


if __name__ == "__main__":
    test_natural_login()