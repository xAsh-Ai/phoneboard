"""
Google Login Test via CDP - With Advanced Bot Detection Evasion

This test uses Playwright CDP connection with comprehensive stealth mode:
- WebDriver flag removal
- User-Agent and navigator property fixing
- Human-like typing and clicking
- Random delays and behavioral humanization

Author: PhoneBoard Development Team
Created: 2025-01-06
Updated: 2025-01-06 (Added stealth mode)
"""

import asyncio
import logging
import pytest
import pytest_asyncio

from src.youtube.cdp_chrome_manager import CDPChromeManager, StealthMode

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Test configuration
TEST_DEVICE_ID = "988919484344525849"  # Samsung SM-G9550
DEVICE_INDEX = 0

# Test Google account (replace with real credentials for testing)
TEST_EMAIL = "hathithanhnhan475@gmail.com"
TEST_PASSWORD = "hv34QSj1miXt11F"


@pytest_asyncio.fixture
async def cdp_manager():
    """Fixture: CDP Chrome Manager with Stealth Mode"""
    manager = CDPChromeManager()
    await manager.initialize_playwright()
    yield manager
    await manager.cleanup_all()


@pytest.mark.asyncio
async def test_google_login_navigation(cdp_manager):
    """
    Test: Navigate to Google Login Page with Stealth Mode

    Steps:
    1. Connect to Chrome via CDP
    2. Apply stealth mode
    3. Navigate to accounts.google.com
    4. Wait for page to load
    5. Check if login form is visible
    6. Pause for manual inspection
    """
    logger.info("=" * 60)
    logger.info("Google Login Navigation Test (with Stealth Mode)")
    logger.info("=" * 60)

    # Setup CDP connection with stealth enabled
    connection_info = await cdp_manager.setup_device(TEST_DEVICE_ID, DEVICE_INDEX, stealth=True)
    page = await cdp_manager.get_page(TEST_DEVICE_ID)

    logger.info("✅ CDP connected with STEALTH MODE enabled")
    logger.info("   - WebDriver flags removed")
    logger.info("   - User-Agent fixed to Chrome 108 Mobile")
    logger.info("   - Navigator properties fixed")
    logger.info("   - Automation indicators hidden")

    # Navigate to Google login page
    logger.info("\nNavigating to Google login...")
    await page.goto("https://accounts.google.com/", wait_until="domcontentloaded", timeout=15000)
    await asyncio.sleep(2)  # Wait for page to fully render

    logger.info(f"✅ Page loaded: {await page.title()}")
    logger.info(f"Current URL: {page.url}")

    # Check stealth effectiveness
    logger.info("\n🔍 Checking stealth effectiveness...")
    webdriver_check = await page.evaluate("() => navigator.webdriver")
    user_agent = await page.evaluate("() => navigator.userAgent")
    platform = await page.evaluate("() => navigator.platform")
    vendor = await page.evaluate("() => navigator.vendor")

    logger.info(f"  navigator.webdriver: {webdriver_check} (should be False)")
    logger.info(f"  navigator.userAgent: {user_agent}")
    logger.info(f"  navigator.platform: {platform}")
    logger.info(f"  navigator.vendor: {vendor}")

    # Try to detect email input field
    try:
        email_input = await page.wait_for_selector('input[type="email"]', timeout=5000)
        logger.info("✅ Email input field detected")

        # Check if it's visible
        is_visible = await email_input.is_visible()
        logger.info(f"Email input visible: {is_visible}")

    except Exception as e:
        logger.warning(f"⚠️ Could not detect email input: {e}")

    # Check for any bot detection messages
    page_content = await page.content()
    if "unusual traffic" in page_content.lower() or "verify you're not a robot" in page_content.lower():
        logger.error("❌ BOT DETECTION TRIGGERED")
    else:
        logger.info("✅ No bot detection messages found")

    # Pause for manual inspection
    logger.info("=" * 60)
    logger.info("PAUSING FOR MANUAL INSPECTION (30 seconds)")
    logger.info("Check the device screen to see the login page")
    logger.info("=" * 60)

    await asyncio.sleep(30)

    logger.info("Test complete")


@pytest.mark.asyncio
async def test_google_login_full_flow(cdp_manager):
    """
    Test: Full Google Login Flow with Human-Like Interactions

    This test uses advanced stealth techniques:
    - Character-by-character typing with random delays
    - Realistic mouse movements before clicks
    - Human-like pauses between actions
    - Natural timing variability

    Steps:
    1. Navigate to Google login
    2. Enter email (human typing)
    3. Click "Next" (human click)
    4. Enter password (human typing)
    5. Click "Next" (human click)
    6. Check if login successful
    """
    logger.info("=" * 60)
    logger.info("Google Login Full Flow Test (STEALTH MODE)")
    logger.info("=" * 60)

    if TEST_EMAIL == "your_test_email@gmail.com":
        logger.error("❌ TEST SKIPPED - Please set TEST_EMAIL and TEST_PASSWORD")
        pytest.skip("Real Google credentials not configured")

    # Setup CDP connection with stealth enabled
    connection_info = await cdp_manager.setup_device(TEST_DEVICE_ID, DEVICE_INDEX, stealth=True)
    page = await cdp_manager.get_page(TEST_DEVICE_ID)

    logger.info("Step 1: Navigate to Google login...")
    await page.goto("https://accounts.google.com/", wait_until="domcontentloaded", timeout=15000)

    # Human-like pause (reading the page)
    await StealthMode.human_pause(1.5, 3.0)

    try:
        # Step 2: Enter email with HUMAN TYPING
        logger.info("Step 2: Entering email (human-like typing)...")
        logger.info(f"   Email: {TEST_EMAIL}")
        logger.info("   Technique: Character-by-character with random delays")

        email_input_selector = 'input[type="email"]'
        await StealthMode.human_type(page, email_input_selector, TEST_EMAIL, TEST_DEVICE_ID)

        # Human pause after typing
        await StealthMode.human_pause(0.5, 1.5)
        logger.info("✅ Email entered with human-like behavior")

        # Step 3: Click "Next" with HUMAN CLICK
        logger.info("Step 3: Clicking Next button (human-like click)...")
        logger.info("   Technique: Mouse movement + realistic pointer events")

        next_button_selector = 'button:has-text("다음"), button:has-text("Next")'
        await StealthMode.human_click(page, next_button_selector, TEST_DEVICE_ID)

        # Wait for password page to load
        await StealthMode.human_pause(2.0, 4.0)
        logger.info("✅ Next button clicked, waiting for password page...")

        # Step 4: Enter password with HUMAN TYPING
        logger.info("Step 4: Entering password (human-like typing)...")
        logger.info("   Technique: Variable typing speed with hesitation")

        password_input_selector = 'input[type="password"]'
        await page.wait_for_selector(password_input_selector, timeout=10000)
        await StealthMode.human_type(page, password_input_selector, TEST_PASSWORD, TEST_DEVICE_ID)

        # Human pause after password
        await StealthMode.human_pause(0.8, 2.0)
        logger.info("✅ Password entered")

        # Step 5: Click "Next" with HUMAN CLICK
        logger.info("Step 5: Clicking Next button (final login)...")

        next_button2_selector = 'button:has-text("다음"), button:has-text("Next")'
        await StealthMode.human_click(page, next_button2_selector, TEST_DEVICE_ID)

        # Wait for login to complete
        await StealthMode.human_pause(3.0, 6.0)
        logger.info("✅ Login submitted, waiting for result...")

        # Step 6: Check if login successful
        logger.info("Step 6: Verifying login success...")
        current_url = page.url
        logger.info(f"Current URL: {current_url}")

        # Check for bot detection
        page_content = await page.content()
        bot_detection_phrases = [
            "unusual traffic",
            "automated requests",
            "verify you're not a robot",
            "captcha",
            "suspicious activity",
            "browser may not be safe",
            "unsafe browser"
        ]

        detected = False
        for phrase in bot_detection_phrases:
            if phrase.lower() in page_content.lower():
                logger.error(f"❌ BOT DETECTION: Found '{phrase}'")
                detected = True

        if detected:
            logger.error("=" * 60)
            logger.error("❌ LOGIN FAILED - Bot Detection Triggered")
            logger.error("=" * 60)
            logger.error("Google detected automation despite stealth mode.")
            logger.error("This may indicate:")
            logger.error("1. Account has previous automation history")
            logger.error("2. IP address is flagged")
            logger.error("3. Additional evasion techniques needed")
            logger.error("=" * 60)

            # Take screenshot for debugging
            await page.screenshot(path="screenshots/debug/bot_detection_failure.png")

            assert False, "Bot detection triggered despite stealth mode"

        # Check if login successful
        if "myaccount.google.com" in current_url or "youtube.com" in current_url:
            logger.info("=" * 60)
            logger.info("✅ LOGIN SUCCESSFUL - Stealth mode worked!")
            logger.info("=" * 60)
            logger.info("Google did not detect automation.")
            logger.info("Stealth techniques were effective:")
            logger.info("  ✓ WebDriver flags removed")
            logger.info("  ✓ User-Agent properly set")
            logger.info("  ✓ Human-like typing and clicking")
            logger.info("  ✓ Natural timing and pauses")
            logger.info("=" * 60)

        elif "challenge" in current_url or "verify" in current_url:
            logger.warning("=" * 60)
            logger.warning("⚠️ 2FA/CAPTCHA required - Manual intervention needed")
            logger.warning("=" * 60)
            logger.warning("This is normal for accounts with 2FA enabled.")
            logger.warning("Waiting 60 seconds for manual 2FA completion...")
            logger.warning("=" * 60)
            await asyncio.sleep(60)

        else:
            logger.error("=" * 60)
            logger.error(f"❌ Login may have failed - URL: {current_url}")
            logger.error("=" * 60)

            # Check page content for error messages
            if "wrong password" in page_content.lower() or "incorrect" in page_content.lower():
                logger.error("Wrong password detected")
            elif "account" in page_content.lower() and "disabled" in page_content.lower():
                logger.error("Account disabled")
            else:
                logger.error("Unknown error - check screenshots")

            await page.screenshot(path="screenshots/debug/login_unknown_failure.png")

    except Exception as e:
        logger.error(f"❌ Login failed: {e}")
        logger.info("Taking screenshot for debugging...")
        await page.screenshot(path="screenshots/debug/login_exception.png")
        raise


@pytest.mark.asyncio
async def test_google_login_detection_check(cdp_manager):
    """
    Test: Check for Bot Detection During Login (with Stealth)

    This test specifically checks if Google shows bot detection
    warnings during the login process when using stealth mode.
    """
    logger.info("=" * 60)
    logger.info("Bot Detection Check During Login (Stealth Mode)")
    logger.info("=" * 60)

    # Setup CDP connection with stealth
    connection_info = await cdp_manager.setup_device(TEST_DEVICE_ID, DEVICE_INDEX, stealth=True)
    page = await cdp_manager.get_page(TEST_DEVICE_ID)

    # Navigate to login page
    logger.info("Navigating to Google login with stealth mode...")
    await page.goto("https://accounts.google.com/", wait_until="domcontentloaded", timeout=15000)
    await asyncio.sleep(3)

    # Get page content
    page_content = await page.content()
    page_text = await page.evaluate("() => document.body.innerText")

    # Check for bot detection indicators
    bot_detection_phrases = [
        "unusual traffic",
        "automated requests",
        "verify you're not a robot",
        "captcha",
        "suspicious activity",
        "unusual activity",
        "browser may not be safe",
        "unsafe browser"
    ]

    detected_phrases = []
    for phrase in bot_detection_phrases:
        if phrase.lower() in page_text.lower():
            detected_phrases.append(phrase)

    if detected_phrases:
        logger.error("=" * 60)
        logger.error("❌ BOT DETECTION TRIGGERED (Despite Stealth Mode)")
        logger.error("=" * 60)
        logger.error(f"Detected phrases: {detected_phrases}")
        logger.error("")
        logger.error("Stealth techniques applied:")
        logger.error("  ✓ navigator.webdriver = false")
        logger.error("  ✓ User-Agent = Chrome 108 Mobile")
        logger.error("  ✓ navigator.platform = Linux armv8l")
        logger.error("  ✓ navigator.vendor = Google Inc.")
        logger.error("  ✓ Automation indicators hidden")
        logger.error("")
        logger.error("Possible reasons for detection:")
        logger.error("  1. IP address flagged (need VPN rotation)")
        logger.error("  2. Account has automation history")
        logger.error("  3. Device fingerprint detected")
        logger.error("  4. Additional browser properties need fixing")
        logger.error("=" * 60)

        # Take screenshot for evidence
        await page.screenshot(path="screenshots/debug/bot_detection_login_stealth.png")

        assert False, f"Bot detection triggered despite stealth mode: {detected_phrases}"
    else:
        logger.info("=" * 60)
        logger.info("✅ NO BOT DETECTION - Stealth mode successful!")
        logger.info("=" * 60)
        logger.info(f"Page title: {await page.title()}")
        logger.info(f"URL: {page.url}")
        logger.info("")
        logger.info("Applied stealth techniques:")
        logger.info("  ✓ WebDriver flags removed")
        logger.info("  ✓ User-Agent properly set")
        logger.info("  ✓ Navigator properties fixed")
        logger.info("  ✓ Automation indicators hidden")
        logger.info("=" * 60)

    # Check for login form elements
    try:
        email_input = await page.wait_for_selector('input[type="email"]', timeout=5000)
        logger.info("✅ Email input field found")

        # Try to find "Next" button
        next_button = await page.query_selector('button:has-text("다음"), button:has-text("Next")')
        if next_button:
            logger.info("✅ Next button found")

    except Exception as e:
        logger.warning(f"⚠️ Could not find expected login elements: {e}")


@pytest.mark.asyncio
async def test_stealth_verification(cdp_manager):
    """
    Test: Verify Stealth Mode Implementation

    This test checks that all stealth techniques are properly applied:
    - navigator.webdriver is false
    - User-Agent is correct
    - Platform, vendor are correct
    - Automation indicators are hidden
    """
    logger.info("=" * 60)
    logger.info("Stealth Mode Verification Test")
    logger.info("=" * 60)

    # Setup CDP with stealth
    connection_info = await cdp_manager.setup_device(TEST_DEVICE_ID, DEVICE_INDEX, stealth=True)
    page = await cdp_manager.get_page(TEST_DEVICE_ID)

    # Navigate to test page
    await page.goto("https://www.google.com", wait_until="domcontentloaded")
    await asyncio.sleep(2)

    logger.info("\n🔍 Verifying stealth properties...")

    # Check 1: navigator.webdriver
    webdriver = await page.evaluate("() => navigator.webdriver")
    logger.info(f"\n1. navigator.webdriver: {webdriver}")
    assert webdriver is False, "navigator.webdriver should be false"
    logger.info("   ✅ PASS: WebDriver flag is false")

    # Check 2: User-Agent
    user_agent = await page.evaluate("() => navigator.userAgent")
    logger.info(f"\n2. navigator.userAgent: {user_agent}")
    assert "Chrome/108" in user_agent, "User-Agent should contain Chrome/108"
    assert "Mobile" in user_agent, "User-Agent should contain Mobile"
    logger.info("   ✅ PASS: User-Agent is correct")

    # Check 3: Platform
    platform = await page.evaluate("() => navigator.platform")
    logger.info(f"\n3. navigator.platform: {platform}")
    assert platform == "Linux armv8l", "Platform should be Linux armv8l"
    logger.info("   ✅ PASS: Platform is correct")

    # Check 4: Vendor
    vendor = await page.evaluate("() => navigator.vendor")
    logger.info(f"\n4. navigator.vendor: {vendor}")
    assert vendor == "Google Inc.", "Vendor should be Google Inc."
    logger.info("   ✅ PASS: Vendor is correct")

    # Check 5: Languages
    languages = await page.evaluate("() => navigator.languages")
    logger.info(f"\n5. navigator.languages: {languages}")
    assert len(languages) > 0, "Languages should not be empty"
    logger.info("   ✅ PASS: Languages are set")

    # Check 6: Hardware Concurrency
    cores = await page.evaluate("() => navigator.hardwareConcurrency")
    logger.info(f"\n6. navigator.hardwareConcurrency: {cores}")
    assert cores == 8, "Hardware concurrency should be 8"
    logger.info("   ✅ PASS: Hardware concurrency is correct")

    # Check 7: Max Touch Points
    touch_points = await page.evaluate("() => navigator.maxTouchPoints")
    logger.info(f"\n7. navigator.maxTouchPoints: {touch_points}")
    assert touch_points == 5, "Max touch points should be 5"
    logger.info("   ✅ PASS: Max touch points is correct")

    # Check 8: Automation indicators
    phantom = await page.evaluate("() => typeof window.callPhantom === 'undefined'")
    dom_automation = await page.evaluate("() => typeof window.domAutomation === 'undefined'")
    logger.info(f"\n8. Automation indicators hidden:")
    logger.info(f"   - window.callPhantom undefined: {phantom}")
    logger.info(f"   - window.domAutomation undefined: {dom_automation}")
    assert phantom and dom_automation, "Automation indicators should be hidden"
    logger.info("   ✅ PASS: Automation indicators hidden")

    logger.info("\n" + "=" * 60)
    logger.info("✅ ALL STEALTH CHECKS PASSED")
    logger.info("=" * 60)
    logger.info("Stealth mode is properly implemented and active.")
    logger.info("=" * 60)
