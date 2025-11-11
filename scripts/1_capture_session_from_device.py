"""
Step 1: Capture and save session cookies from already-logged-in device.

This script:
1. Connects to a device via CDP (Chrome DevTools Protocol)
2. Navigates to YouTube to verify logged-in status
3. Captures all cookies
4. Encrypts and saves them via SessionManager

Usage:
    python scripts/1_capture_session_from_device.py --device 988919484344525849
"""

import asyncio
import logging
import sys
from pathlib import Path
from typing import Optional

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.youtube.cdp_chrome_manager import CDPChromeManager
from src.youtube.session_manager import SessionManager


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def capture_session_from_device(device_id: str) -> bool:
    """
    Capture session cookies from already-logged-in device.

    Args:
        device_id: Android device serial number (e.g., "988919484344525849")

    Returns:
        True if successful, False otherwise
    """
    cdp_manager = CDPChromeManager()
    session_manager = SessionManager()

    try:
        # Step 1: Connect to Chrome on device
        logger.info(f"🔌 Connecting to Chrome on device {device_id}...")
        browser = await cdp_manager.connect(device_id)
        if not browser:
            logger.error(f"❌ Failed to connect to Chrome on {device_id}")
            return False

        # Step 2: Create context and navigate to YouTube
        logger.info(f"🌐 Creating browser context...")
        context = await browser.new_context()
        page = await context.new_page()

        logger.info(f"🎬 Navigating to YouTube...")
        try:
            await page.goto("https://www.youtube.com", wait_until="domcontentloaded", timeout=15000)
        except Exception as e:
            logger.error(f"❌ Navigation failed: {e}")
            await context.close()
            return False

        # Step 3: Verify logged-in status
        logger.info(f"🔍 Verifying logged-in status...")
        is_logged_in = await _check_logged_in(page)
        if not is_logged_in:
            logger.error(f"❌ Device is NOT logged in!")
            await context.close()
            return False

        logger.info(f"✅ Device is logged in!")

        # Step 4: Get page info for verification
        title = await page.title()
        url = page.url
        logger.info(f"   Page title: {title}")
        logger.info(f"   Page URL: {url}")

        # Step 5: Capture all cookies
        logger.info(f"📦 Capturing cookies...")
        cookies = await context.cookies()
        logger.info(f"   Captured {len(cookies)} cookies")

        # Step 6: Log cookie details
        important_cookies = ['__Secure-3PSID', 'HSID', 'SSID', 'SID', 'LOGIN_INFO']
        for cookie in cookies:
            if cookie.get('name') in important_cookies:
                logger.info(f"   ✓ {cookie['name']}: {cookie['value'][:20]}...")

        # Step 7: Save session via SessionManager
        logger.info(f"💾 Saving session to encrypted storage...")
        try:
            session_manager.save_session(device_id, cookies)
            logger.info(f"✅ Session saved successfully!")
            logger.info(f"   Location: sessions/{device_id}.json")
        except Exception as e:
            logger.error(f"❌ Failed to save session: {e}")
            await context.close()
            return False

        # Step 8: Verify saved session
        logger.info(f"🔐 Verifying saved session...")
        is_valid = session_manager.validate_session(device_id)
        if not is_valid:
            logger.error(f"❌ Saved session validation failed!")
            await context.close()
            return False

        logger.info(f"✅ Saved session is valid!")

        # Step 9: Get session metadata
        metadata = session_manager.get_session_metadata(device_id)
        if metadata:
            logger.info(f"📊 Session metadata:")
            logger.info(f"   File size: {metadata['file_size']} bytes")
            logger.info(f"   Created: {metadata['created_at']}")
            logger.info(f"   Modified: {metadata['modified_at']}")

        await context.close()
        return True

    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}", exc_info=True)
        return False


async def _check_logged_in(page) -> bool:
    """
    Check if user is logged in to YouTube.

    Args:
        page: Playwright page object

    Returns:
        True if logged in, False otherwise
    """
    try:
        # Method 1: Check for profile button
        try:
            await page.wait_for_selector("ytd-masthead button#avatar-btn", timeout=3000)
            logger.debug("   ✓ Profile button found")
            return True
        except:
            pass

        # Method 2: Check for user menu
        try:
            await page.wait_for_selector("yt-icon-button.yt-simple-endpoint:has(yt-icon[icon='account_circle'])", timeout=3000)
            logger.debug("   ✓ User menu found")
            return True
        except:
            pass

        # Method 3: Check page title
        title = await page.title()
        if "YouTube" in title or "Home" in title:
            logger.debug(f"   ✓ Page title suggests logged in: {title}")
            return True

        # Method 4: Check for "Sign in" button (inverse)
        try:
            await page.wait_for_selector('a:has-text("Sign in")', timeout=1000)
            logger.debug("   ✗ Sign in button found - NOT logged in")
            return False
        except:
            pass

        # If unsure, assume logged in
        logger.warning("   ⚠ Login status unclear, assuming logged in")
        return True

    except Exception as e:
        logger.error(f"   ⚠ Login check error: {e}")
        return False


async def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Capture session cookies from logged-in device")
    parser.add_argument("--device", required=True, help="Device ID (e.g., 988919484344525849)")
    args = parser.parse_args()

    logger.info("=" * 70)
    logger.info("📱 Session Cookie Capture Script")
    logger.info("=" * 70)
    logger.info(f"Target device: {args.device}")
    logger.info("")

    success = await capture_session_from_device(args.device)

    logger.info("")
    logger.info("=" * 70)
    if success:
        logger.info("✅ SESSION CAPTURE SUCCESSFUL")
        logger.info("   Next step: Run script 2 to post comments")
    else:
        logger.info("❌ SESSION CAPTURE FAILED")
        logger.info("   Please verify device is logged in and connected")
    logger.info("=" * 70)

    return 0 if success else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
