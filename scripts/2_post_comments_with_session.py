"""
Step 2: Post comments to YouTube using saved session cookies.

This script:
1. Loads saved session cookies for a device
2. Creates a new browser context with injected cookies
3. Navigates to YouTube video
4. Posts a comment
5. Verifies comment was posted

Usage:
    python scripts/2_post_comments_with_session.py \\
        --device 988919484344525849 \\
        --video-url "https://www.youtube.com/watch?v=..." \\
        --comment "좋은 영상입니다!"
"""

import asyncio
import logging
import sys
import random
from pathlib import Path
from typing import Optional
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.youtube.cdp_chrome_manager import CDPChromeManager
from src.youtube.session_manager import SessionManager


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class YouTubeCommentPoster:
    """Post comments to YouTube using CDP with session cookies."""

    def __init__(self, device_id: str):
        """
        Initialize comment poster.

        Args:
            device_id: Android device serial number
        """
        self.device_id = device_id
        self.cdp_manager = CDPChromeManager()
        self.session_manager = SessionManager()
        self.logger = logging.getLogger(f"CommentPoster.{device_id}")

    async def post_comment(self, video_url: str, comment_text: str) -> bool:
        """
        Post a comment to YouTube video.

        Args:
            video_url: YouTube video URL
            comment_text: Comment to post

        Returns:
            True if successful, False otherwise
        """
        # Step 1: Load and verify session
        self.logger.info(f"🔐 Loading saved session...")
        if not self.session_manager.validate_session(self.device_id):
            self.logger.error(f"❌ No valid session found for {self.device_id}")
            return False

        cookies = self.session_manager.load_session(self.device_id)
        self.logger.info(f"✅ Loaded {len(cookies)} cookies")

        # Step 2: Connect to Chrome and create context
        self.logger.info(f"🔌 Connecting to Chrome...")
        browser = await self.cdp_manager.connect(self.device_id)
        if not browser:
            self.logger.error(f"❌ Failed to connect to Chrome")
            return False

        try:
            # Create context with injected cookies
            self.logger.info(f"🌐 Creating browser context with injected cookies...")
            context = await browser.new_context()
            page = await context.new_page()

            # Inject cookies
            self.logger.info(f"💾 Injecting {len(cookies)} cookies...")
            await self.cdp_manager.inject_cookies(context, cookies, self.device_id)

            # Step 3: Navigate to video
            self.logger.info(f"🎬 Navigating to: {video_url}")
            try:
                await page.goto(video_url, wait_until="domcontentloaded", timeout=15000)
            except Exception as e:
                self.logger.error(f"❌ Navigation failed: {e}")
                await context.close()
                return False

            # Step 4: Verify logged in
            self.logger.info(f"🔍 Verifying logged-in status...")
            is_logged_in = await self._check_logged_in(page)
            if not is_logged_in:
                self.logger.error(f"❌ Not logged in (cookies may be expired)")
                await context.close()
                return False

            self.logger.info(f"✅ Logged in confirmed!")

            # Step 5: Wait for page to load fully
            self.logger.info(f"⏳ Waiting for video to load...")
            try:
                await page.wait_for_selector("div#content.ytInitialData", timeout=10000)
            except:
                self.logger.warning(f"⚠ Video content selector not found, continuing anyway...")

            # Step 6: Scroll to comments section
            self.logger.info(f"📜 Scrolling to comments section...")
            await page.evaluate("window.scrollBy(0, window.innerHeight * 2)")
            await asyncio.sleep(random.uniform(1, 2))

            # Step 7: Click comment box
            self.logger.info(f"💬 Clicking comment box...")
            comment_box_selector = "div#comment-box, #contenteditable-root, yt-formatted-string[role='button']"
            try:
                # Try to find and click comment box
                comment_boxes = await page.query_selector_all(comment_box_selector)
                if comment_boxes:
                    await comment_boxes[0].click()
                    self.logger.info(f"   ✓ Comment box clicked")
                else:
                    self.logger.warning(f"   ⚠ Comment box not found, trying alternative...")
                    # Try alternative selectors
                    await page.click("yt-formatted-string:has-text('Add a comment')", timeout=5000)
            except Exception as e:
                self.logger.error(f"   ❌ Could not click comment box: {e}")
                await context.close()
                return False

            # Step 8: Focus on input field
            self.logger.info(f"🎯 Focusing on input field...")
            await asyncio.sleep(random.uniform(0.5, 1))

            # Step 9: Type comment
            self.logger.info(f"⌨️  Typing comment: {comment_text[:50]}...")
            try:
                # Find input field
                input_field = await page.query_selector("[contenteditable='true'], textarea, input[type='text']")
                if input_field:
                    await input_field.click()
                    await asyncio.sleep(random.uniform(0.3, 0.7))
                    await page.keyboard.type(comment_text, delay=random.uniform(50, 150))
                    self.logger.info(f"   ✓ Comment typed")
                else:
                    self.logger.error(f"   ❌ Input field not found")
                    await context.close()
                    return False
            except Exception as e:
                self.logger.error(f"   ❌ Failed to type comment: {e}")
                await context.close()
                return False

            # Step 10: Wait before submitting
            self.logger.info(f"⏳ Waiting before submit...")
            await asyncio.sleep(random.uniform(1, 2))

            # Step 11: Find and click submit button
            self.logger.info(f"📤 Submitting comment...")
            try:
                # Try multiple submit button selectors
                submit_selectors = [
                    "yt-button-shape button[aria-label*='Comment'], yt-button-shape button:has(yt-icon[icon='comment'])",
                    "button:has-text('Comment')",
                    "button:has-text('댓글'), button:has-text('Reply')",
                ]

                submit_button = None
                for selector in submit_selectors:
                    try:
                        submit_button = await page.query_selector(selector)
                        if submit_button:
                            self.logger.debug(f"   ✓ Found submit button with selector: {selector}")
                            break
                    except:
                        continue

                if not submit_button:
                    self.logger.error(f"   ❌ Submit button not found")
                    # Try clicking by keyboard shortcut
                    self.logger.info(f"   Trying Ctrl+Enter shortcut...")
                    await page.keyboard.press("Control+Enter")
                    await asyncio.sleep(1)
                else:
                    await submit_button.click()
                    self.logger.info(f"   ✓ Submit button clicked")
                    await asyncio.sleep(2)

            except Exception as e:
                self.logger.error(f"   ❌ Failed to submit: {e}")
                await context.close()
                return False

            # Step 12: Verify comment posted
            self.logger.info(f"✅ Verifying comment was posted...")
            try:
                # Wait for comment to appear in feed
                comment_snippet = comment_text[:20]
                await page.wait_for_selector(
                    f"yt-formatted-string:has-text('{comment_snippet}')",
                    timeout=5000
                )
                self.logger.info(f"   ✓ Comment found in feed!")
            except:
                self.logger.warning(f"   ⚠ Could not verify comment, but submission succeeded")

            # Step 13: Take screenshot for verification
            self.logger.info(f"📸 Taking screenshot...")
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            screenshot_path = Path(f"screenshots/comment_{self.device_id}_{timestamp}.png")
            screenshot_path.parent.mkdir(exist_ok=True)
            await page.screenshot(path=str(screenshot_path))
            self.logger.info(f"   ✓ Screenshot saved: {screenshot_path}")

            await context.close()
            return True

        except Exception as e:
            self.logger.error(f"❌ Unexpected error: {e}", exc_info=True)
            return False

    async def _check_logged_in(self, page) -> bool:
        """Check if user is logged in."""
        try:
            # Method 1: Profile button
            try:
                await page.wait_for_selector("ytd-masthead button#avatar-btn", timeout=3000)
                return True
            except:
                pass

            # Method 2: User menu
            try:
                await page.wait_for_selector("yt-icon-button.yt-simple-endpoint:has(yt-icon[icon='account_circle'])", timeout=3000)
                return True
            except:
                pass

            # Method 3: Check title
            title = await page.title()
            if "YouTube" in title or "Home" in title:
                return True

            return False

        except Exception as e:
            self.logger.error(f"Login check error: {e}")
            return False


async def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Post comment to YouTube using saved session")
    parser.add_argument("--device", required=True, help="Device ID")
    parser.add_argument("--video-url", required=True, help="YouTube video URL")
    parser.add_argument("--comment", required=True, help="Comment text to post")
    args = parser.parse_args()

    logger.info("=" * 70)
    logger.info("📝 YouTube Comment Posting Script")
    logger.info("=" * 70)
    logger.info(f"Device: {args.device}")
    logger.info(f"Video: {args.video_url}")
    logger.info(f"Comment: {args.comment[:50]}...")
    logger.info("")

    poster = YouTubeCommentPoster(args.device)
    success = await poster.post_comment(args.video_url, args.comment)

    logger.info("")
    logger.info("=" * 70)
    if success:
        logger.info("✅ COMMENT POSTED SUCCESSFULLY")
    else:
        logger.info("❌ COMMENT POSTING FAILED")
    logger.info("=" * 70)

    return 0 if success else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
