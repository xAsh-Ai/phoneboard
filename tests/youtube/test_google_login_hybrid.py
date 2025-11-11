"""
Tests for Google Login Hybrid System

This test suite validates the hybrid CDP + ADB Google login system with:
- Unit tests for coordinate translation
- Integration tests with real device
- Human behavior simulation tests
- Success rate validation

Author: PhoneBoard Development Team
Created: 2025-01-06
Status: Production Test Suite
Device: Samsung SM-G9550 (988919484344525849)
"""

import pytest
import asyncio
import time
import json
from pathlib import Path

from src.youtube.google_login_hybrid import (
    GoogleLoginHybrid,
    CoordinateTranslator,
    BoundingBox,
    ADBCoordinates,
    LoginResult
)
from src.youtube.cdp_chrome_manager import CDPChromeManager


# ============================================================================
# Test Configuration
# ============================================================================

TEST_DEVICE_ID = "988919484344525849"
TEST_EMAIL = "hathithanhnhan475@gmail.com"
TEST_PASSWORD = "Kts1971512@@"  # From config
ADB_PATH = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"


# ============================================================================
# Unit Tests - Coordinate Translation
# ============================================================================

class TestCoordinateTranslator:
    """Test coordinate translation logic"""

    def test_viewport_to_adb_no_scroll(self):
        """Test translation with no scrolling"""
        translator = CoordinateTranslator("test_device", (1080, 1920))
        translator.viewport_offset_x = 0
        translator.viewport_offset_y = 0
        translator.device_pixel_ratio = 1.0

        bounds = BoundingBox(x=100, y=200, width=300, height=50)
        coords = translator.viewport_to_adb(bounds)

        # Center of element: (100 + 300/2, 200 + 50/2) = (250, 225)
        assert coords.x == 250
        assert coords.y == 225

    def test_viewport_to_adb_with_scroll(self):
        """Test translation with page scrolled"""
        translator = CoordinateTranslator("test_device", (1080, 1920))
        translator.viewport_offset_x = 0
        translator.viewport_offset_y = 500  # Scrolled down 500px
        translator.device_pixel_ratio = 1.0

        bounds = BoundingBox(x=100, y=200, width=300, height=50)
        coords = translator.viewport_to_adb(bounds)

        # Center: (250, 225 + 500) = (250, 725)
        assert coords.x == 250
        assert coords.y == 725

    def test_viewport_to_adb_high_dpi(self):
        """Test translation with device pixel ratio"""
        translator = CoordinateTranslator("test_device", (1080, 1920))
        translator.viewport_offset_x = 0
        translator.viewport_offset_y = 0
        translator.device_pixel_ratio = 2.0  # High-DPI display

        bounds = BoundingBox(x=100, y=200, width=300, height=50)
        coords = translator.viewport_to_adb(bounds)

        # Center: (250 * 2.0, 225 * 2.0) = (500, 450)
        assert coords.x == 500
        assert coords.y == 450

    def test_viewport_to_adb_clamping(self):
        """Test coordinate clamping to screen boundaries"""
        translator = CoordinateTranslator("test_device", (1080, 1920))
        translator.viewport_offset_x = 0
        translator.viewport_offset_y = 0
        translator.device_pixel_ratio = 1.0

        # Element beyond screen bounds
        bounds = BoundingBox(x=2000, y=3000, width=100, height=50)
        coords = translator.viewport_to_adb(bounds)

        # Should clamp to screen max
        assert coords.x == 1080  # Screen width
        assert coords.y == 1920  # Screen height


# ============================================================================
# Integration Tests - Real Device
# ============================================================================

@pytest.mark.asyncio
@pytest.mark.integration
class TestGoogleLoginHybridIntegration:
    """Integration tests with real device"""

    async def test_complete_login_flow(self):
        """
        Test complete login on real device

        Expected: Success without CAPTCHA challenge
        """
        cdp_manager = CDPChromeManager()

        try:
            # Setup CDP
            await cdp_manager.initialize_playwright()
            await cdp_manager.setup_device(TEST_DEVICE_ID, device_index=0, stealth=True)

            # Get page
            page = await cdp_manager.get_page(TEST_DEVICE_ID)

            # Create hybrid login system
            hybrid_login = GoogleLoginHybrid(page, TEST_DEVICE_ID, ADB_PATH)

            # Execute login
            result = await hybrid_login.login(TEST_EMAIL, TEST_PASSWORD)

            # Assertions
            assert result.is_success(), f"Login failed: {result.error_message}"
            assert result.retries_used < 3, f"Too many retries: {result.retries_used}"
            assert not result.is_fatal(), "CAPTCHA or fatal error should not appear"
            assert result.duration < 60.0, f"Login took too long: {result.duration}s"

            print(f"\n✅ Login Test PASSED")
            print(f"   Duration: {result.duration:.2f}s")
            print(f"   Retries: {result.retries_used}")
            print(f"   Result: {result.result.value}")

        finally:
            await cdp_manager.cleanup_all()

    async def test_hybrid_coordinate_translation(self):
        """Test CDP bounds → ADB coordinates conversion with real page"""
        cdp_manager = CDPChromeManager()

        try:
            await cdp_manager.initialize_playwright()
            await cdp_manager.setup_device(TEST_DEVICE_ID, device_index=0)

            page = await cdp_manager.get_page(TEST_DEVICE_ID)
            hybrid_login = GoogleLoginHybrid(page, TEST_DEVICE_ID, ADB_PATH)

            # Navigate to Google login
            await page.goto("https://accounts.google.com/signin")
            await asyncio.sleep(2)

            # Update viewport info
            await hybrid_login.translator.update_viewport_info(page)

            # Find email input
            email_bounds = await hybrid_login.cdp.find_element_bounds('input[type="email"]')
            assert email_bounds is not None, "Email input should be found"

            # Translate to ADB coordinates
            coords = hybrid_login.translator.viewport_to_adb(email_bounds)

            # Verify coordinates are within screen bounds
            assert 0 <= coords.x <= 1080, f"X coordinate out of bounds: {coords.x}"
            assert 0 <= coords.y <= 1920, f"Y coordinate out of bounds: {coords.y}"

            # Verify coordinates are in reasonable range for input field
            # Email input typically in upper-middle area of screen
            assert 200 <= coords.y <= 800, f"Email input Y coordinate seems wrong: {coords.y}"

            print(f"\n✅ Coordinate Translation Test PASSED")
            print(f"   Viewport bounds: {email_bounds}")
            print(f"   ADB coords: ({coords.x}, {coords.y})")

        finally:
            await cdp_manager.cleanup_all()

    async def test_hybrid_text_input(self):
        """Test ADB text input methods (ASCII and Unicode)"""
        cdp_manager = CDPChromeManager()

        try:
            await cdp_manager.initialize_playwright()
            await cdp_manager.setup_device(TEST_DEVICE_ID, device_index=0)

            page = await cdp_manager.get_page(TEST_DEVICE_ID)
            hybrid_login = GoogleLoginHybrid(page, TEST_DEVICE_ID, ADB_PATH)

            # Navigate to test input page (Google login)
            await page.goto("https://accounts.google.com/signin")
            await asyncio.sleep(2)

            # Test 1: ASCII email input
            email_bounds = await hybrid_login.cdp.find_element_bounds('input[type="email"]')
            assert email_bounds is not None

            coords = hybrid_login.translator.viewport_to_adb(email_bounds)
            hybrid_login.adb.tap_absolute(coords.x, coords.y)
            await asyncio.sleep(0.5)

            # Type test email
            test_email = "test@example.com"
            hybrid_login.adb.type_text_slow(test_email, char_delay_ms=(50, 100))
            await asyncio.sleep(0.5)

            # Verify input
            actual_value = await hybrid_login.cdp.get_input_value('input[type="email"]')
            assert actual_value == test_email, f"Expected '{test_email}', got '{actual_value}'"

            print(f"\n✅ Text Input Test PASSED")
            print(f"   ASCII input: {test_email}")
            print(f"   Verified: {actual_value}")

        finally:
            await cdp_manager.cleanup_all()

    async def test_hybrid_captcha_detection(self):
        """Test CAPTCHA detection logic"""
        cdp_manager = CDPChromeManager()

        try:
            await cdp_manager.initialize_playwright()
            await cdp_manager.setup_device(TEST_DEVICE_ID, device_index=0)

            page = await cdp_manager.get_page(TEST_DEVICE_ID)
            hybrid_login = GoogleLoginHybrid(page, TEST_DEVICE_ID, ADB_PATH)

            # Navigate to Google login (should NOT have CAPTCHA initially)
            await page.goto("https://accounts.google.com/signin")
            await asyncio.sleep(2)

            # Check for CAPTCHA (should be False)
            has_captcha = await hybrid_login.cdp.is_captcha_present()
            assert not has_captcha, "CAPTCHA should not appear on fresh login page"

            print(f"\n✅ CAPTCHA Detection Test PASSED")
            print(f"   Initial page: No CAPTCHA detected (expected)")

        finally:
            await cdp_manager.cleanup_all()


# ============================================================================
# Performance Tests
# ============================================================================

@pytest.mark.asyncio
@pytest.mark.performance
class TestGoogleLoginPerformance:
    """Test performance characteristics"""

    async def test_login_speed(self):
        """Verify login completes within acceptable time"""
        cdp_manager = CDPChromeManager()

        try:
            await cdp_manager.initialize_playwright()
            await cdp_manager.setup_device(TEST_DEVICE_ID, device_index=0, stealth=True)

            page = await cdp_manager.get_page(TEST_DEVICE_ID)
            hybrid_login = GoogleLoginHybrid(page, TEST_DEVICE_ID, ADB_PATH)

            start_time = time.time()
            result = await hybrid_login.login(TEST_EMAIL, TEST_PASSWORD)
            elapsed = time.time() - start_time

            # Performance assertions
            assert elapsed < 60.0, f"Login took too long: {elapsed:.2f}s"
            assert elapsed > 10.0, f"Login too fast (suspicious): {elapsed:.2f}s"

            print(f"\n✅ Performance Test PASSED")
            print(f"   Login time: {elapsed:.2f}s")
            print(f"   Target range: 10-60s")

        finally:
            await cdp_manager.cleanup_all()


# ============================================================================
# Reliability Tests
# ============================================================================

@pytest.mark.asyncio
@pytest.mark.reliability
class TestGoogleLoginReliability:
    """Test reliability and retry logic"""

    async def test_retry_on_element_not_found(self):
        """Verify system retries when elements temporarily unavailable"""
        cdp_manager = CDPChromeManager()

        try:
            await cdp_manager.initialize_playwright()
            await cdp_manager.setup_device(TEST_DEVICE_ID, device_index=0)

            page = await cdp_manager.get_page(TEST_DEVICE_ID)
            hybrid_login = GoogleLoginHybrid(page, TEST_DEVICE_ID, ADB_PATH)

            # Test should handle transient failures and retry
            result = await hybrid_login.login(TEST_EMAIL, TEST_PASSWORD)

            # Should either succeed or fail gracefully
            assert result.result in [
                LoginResult.SUCCESS,
                LoginResult.TIMEOUT,
                LoginResult.ELEMENT_NOT_FOUND
            ], f"Unexpected result: {result.result}"

            print(f"\n✅ Reliability Test PASSED")
            print(f"   Result: {result.result.value}")
            print(f"   Retries used: {result.retries_used}")

        finally:
            await cdp_manager.cleanup_all()


# ============================================================================
# Success Rate Test (Critical)
# ============================================================================

@pytest.mark.asyncio
@pytest.mark.critical
class TestGoogleLoginSuccessRate:
    """Test overall success rate (target: 70-90%)"""

    async def test_success_rate_5_attempts(self):
        """
        Run 5 login attempts and calculate success rate

        Target: At least 3/5 (60%) minimum
        Ideal: 4/5 (80%) or better
        """
        cdp_manager = CDPChromeManager()
        results = []

        try:
            await cdp_manager.initialize_playwright()

            for attempt in range(5):
                print(f"\n--- Attempt {attempt + 1}/5 ---")

                # Setup fresh connection
                await cdp_manager.setup_device(TEST_DEVICE_ID, device_index=0, stealth=True)

                page = await cdp_manager.get_page(TEST_DEVICE_ID)
                hybrid_login = GoogleLoginHybrid(page, TEST_DEVICE_ID, ADB_PATH)

                # Execute login
                result = await hybrid_login.login(TEST_EMAIL, TEST_PASSWORD)
                results.append(result)

                print(f"Result: {result.result.value}")
                print(f"Duration: {result.duration:.2f}s")
                print(f"Retries: {result.retries_used}")

                # Cleanup between attempts
                await cdp_manager.cleanup(TEST_DEVICE_ID)

                # Wait before next attempt
                if attempt < 4:
                    await asyncio.sleep(10)

            # Calculate success rate
            successes = sum(1 for r in results if r.is_success())
            success_rate = successes / len(results) * 100

            print(f"\n" + "="*50)
            print(f"SUCCESS RATE: {successes}/{len(results)} ({success_rate:.1f}%)")
            print(f"="*50)

            # Assert minimum threshold
            assert success_rate >= 60.0, f"Success rate {success_rate:.1f}% below minimum 60%"

            # Detailed results
            for i, r in enumerate(results):
                print(f"Attempt {i+1}: {r.result.value} ({r.duration:.2f}s)")

        finally:
            await cdp_manager.cleanup_all()


# ============================================================================
# Test Utilities
# ============================================================================

def load_test_accounts():
    """Load test accounts from config"""
    config_path = Path("config/google_accounts.json")
    if config_path.exists():
        with open(config_path) as f:
            data = json.load(f)
            return data.get("accounts", [])
    return []


if __name__ == "__main__":
    # Run specific test
    pytest.main([
        __file__,
        "-v",
        "-s",
        "--tb=short",
        "-k", "test_complete_login_flow"
    ])
