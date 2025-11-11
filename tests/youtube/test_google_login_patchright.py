"""
Google Login Test via Patchright - Undetectable Playwright Fork

Patchright is a patched version of Playwright that modifies Chromium binary
to be completely undetectable by Google and other anti-bot systems.

Key differences from regular Playwright:
- Patches browser binary (not just JavaScript)
- Human-like interaction patterns built-in
- Advanced fingerprint evasion
- Session management

Author: PhoneBoard Development Team
Created: 2025-01-06
"""

import asyncio
import logging
import subprocess
from pathlib import Path

# Use Patchright instead of Playwright
from patchright.async_api import async_playwright

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Test configuration
TEST_DEVICE_ID = "988919484344525849"  # Samsung SM-G9550
CDP_PORT = 9222

# Test Google account
TEST_EMAIL = "hathithanhnhan475@gmail.com"
TEST_PASSWORD = "hv34QSj1miXt11F"

# ADB path
ADB_PATH = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"


async def setup_chrome_debugging(device_id: str) -> bool:
    """Setup Chrome with remote debugging enabled"""
    logger.info(f"Setting up Chrome debugging on device {device_id}...")

    # Stop Chrome
    subprocess.run([
        ADB_PATH, "-s", device_id, "shell",
        "am force-stop com.android.chrome"
    ], check=False)

    await asyncio.sleep(1)

    # Setup port forwarding
    subprocess.run([
        ADB_PATH, "-s", device_id, "forward",
        f"tcp:{CDP_PORT}", "localabstract:chrome_devtools_remote"
    ], check=True)

    # Start Chrome
    subprocess.run([
        ADB_PATH, "-s", device_id, "shell",
        "am start -n com.android.chrome/com.google.android.apps.chrome.Main"
    ], check=True)

    await asyncio.sleep(3)
    logger.info("Chrome started with debugging enabled")
    return True


async def test_patchright_google_login():
    """
    Test Google login using Patchright (undetectable Playwright fork)

    Steps:
    1. Connect to Chrome via CDP using Patchright
    2. Navigate to Google login
    3. Enter email (human-like)
    4. Click Next
    5. Enter password (human-like)
    6. Click Next
    7. Verify login success
    """
    logger.info("=" * 60)
    logger.info("PATCHRIGHT - Undetectable Google Login Test")
    logger.info("=" * 60)
    logger.info("Using: Patchright (patched Chromium binary)")
    logger.info("Advantage: Completely undetectable by anti-bot systems")
    logger.info("=" * 60)

    # Setup Chrome debugging
    await setup_chrome_debugging(TEST_DEVICE_ID)

    # Launch Patchright
    async with async_playwright() as p:
        logger.info("\nStep 1: Connecting to Chrome via Patchright CDP...")
        logger.info(f"CDP endpoint: http://localhost:{CDP_PORT}")

        # Connect to Chrome via CDP
        browser = await p.chromium.connect_over_cdp(f"http://localhost:{CDP_PORT}")

        # Get existing page or create new one
        contexts = browser.contexts
        if contexts and len(contexts) > 0:
            context = contexts[0]
            pages = context.pages
            if pages and len(pages) > 0:
                page = pages[0]
            else:
                page = await context.new_page()
        else:
            logger.error("No browser context found")
            return False

        logger.info("✅ Patchright connected to Chrome")
        logger.info(f"Page title: {await page.title()}")

        try:
            # Step 2: Navigate to Google login
            logger.info("\nStep 2: Navigating to Google login...")
            await page.goto("https://accounts.google.com/", wait_until="domcontentloaded", timeout=15000)
            await asyncio.sleep(2)

            logger.info(f"✅ Page loaded: {await page.title()}")
            logger.info(f"Current URL: {page.url}")

            # Step 3: Enter email with Patchright's human-like typing
            logger.info("\nStep 3: Entering email (Patchright human-like typing)...")
            logger.info(f"Email: {TEST_EMAIL}")

            email_input = await page.wait_for_selector('input[type="email"]', timeout=10000)
            await email_input.click()
            await asyncio.sleep(0.5)

            # Patchright automatically adds human-like delays
            await email_input.type(TEST_EMAIL, delay=100)  # 100ms average delay per char
            await asyncio.sleep(1)

            logger.info("✅ Email entered with human-like timing")

            # Step 4: Click Next
            logger.info("\nStep 4: Clicking Next button...")
            next_button = await page.wait_for_selector('button:has-text("다음"), button:has-text("Next")', timeout=5000)
            await next_button.click()
            await asyncio.sleep(3)

            logger.info("✅ Next button clicked, waiting for password page...")

            # Step 5: Enter password
            logger.info("\nStep 5: Entering password...")
            password_input = await page.wait_for_selector('input[type="password"]', timeout=10000)
            await password_input.click()
            await asyncio.sleep(0.5)

            # Human-like password typing
            await password_input.type(TEST_PASSWORD, delay=120)  # Slightly slower for password
            await asyncio.sleep(1)

            logger.info("✅ Password entered")

            # Step 6: Click final Next
            logger.info("\nStep 6: Clicking Next (final login)...")
            next_button2 = await page.wait_for_selector('button:has-text("다음"), button:has-text("Next")', timeout=5000)
            await next_button2.click()
            await asyncio.sleep(5)

            logger.info("✅ Login submitted, waiting for result...")

            # Step 7: Check result
            logger.info("\nStep 7: Verifying login result...")
            current_url = page.url
            logger.info(f"Current URL: {current_url}")

            # Check for success indicators
            if "myaccount.google.com" in current_url or "youtube.com" in current_url:
                logger.info("=" * 60)
                logger.info("✅ LOGIN SUCCESSFUL - Patchright bypassed detection!")
                logger.info("=" * 60)
                logger.info("Patchright's patched Chromium binary was undetectable.")
                logger.info("This confirms that binary-level patches work where")
                logger.info("JavaScript-based stealth mode fails.")
                logger.info("=" * 60)

                # Take success screenshot
                await page.screenshot(path="screenshots/debug/patchright_login_success.png")
                return True

            elif "ort.google.com" in current_url:
                logger.error("=" * 60)
                logger.error("❌ FAILED - ORT security page (bot detected)")
                logger.error("=" * 60)
                logger.error("Even Patchright was detected by Google.")
                logger.error("This suggests:")
                logger.error("1. Account is flagged from previous automation")
                logger.error("2. IP address is blacklisted")
                logger.error("3. Need to use fresh accounts or account warming")
                logger.error("=" * 60)

                await page.screenshot(path="screenshots/debug/patchright_ort_page.png")
                return False

            else:
                logger.warning("=" * 60)
                logger.warning(f"⚠️ Unexpected URL: {current_url}")
                logger.warning("=" * 60)
                logger.warning("Login may require 2FA or verification")
                logger.warning("Check screenshot for details")
                logger.warning("=" * 60)

                await page.screenshot(path="screenshots/debug/patchright_unexpected.png")

                # Check page content
                page_text = await page.evaluate("() => document.body.innerText")
                if "verify" in page_text.lower() or "2fa" in page_text.lower():
                    logger.info("2FA verification required - this is normal")
                    return None  # Inconclusive

                return False

        except Exception as e:
            logger.error(f"❌ Login failed with exception: {e}")
            logger.info("Taking screenshot for debugging...")

            try:
                await page.screenshot(path="screenshots/debug/patchright_exception.png")
            except:
                pass

            raise

        finally:
            await browser.close()


async def main():
    """Main test runner"""
    logger.info("Starting Patchright Google Login Test")
    logger.info("This uses a patched Chromium binary for complete stealth")
    logger.info("")

    result = await test_patchright_google_login()

    if result is True:
        logger.info("\n✅ TEST PASSED - Login successful with Patchright")
        logger.info("Recommendation: Use Patchright for production YouTube automation")
    elif result is False:
        logger.info("\n❌ TEST FAILED - Login detected even with Patchright")
        logger.info("Recommendation: Use account warming strategy instead")
    else:
        logger.info("\n⚠️ TEST INCONCLUSIVE - Manual verification needed")
        logger.info("Recommendation: Complete 2FA manually and save session")


if __name__ == "__main__":
    asyncio.run(main())
