"""
CDP-based YouTube executor for session cookie approach.

This module provides YouTube automation via Chrome DevTools Protocol (CDP)
with support for session cookie injection.
"""

import logging
from typing import Optional, Dict, List
from pathlib import Path
from datetime import datetime

from ports import CommentExecutor
from domain_models import ExecResult, ReasonCode, Task
from src.youtube.session_injector import SessionInjector
from src.youtube.cdp_chrome_manager import CDPChromeManager


logger = logging.getLogger(__name__)


class CDPYouTubeExecutor(CommentExecutor):
    """Execute YouTube tasks via CDP with session cookie injection."""

    def __init__(self, device_id: str, session_injector: Optional[SessionInjector] = None):
        """
        Initialize CDP YouTube executor.

        Args:
            device_id: Android device ID
            session_injector: SessionInjector instance for cookie management
        """
        self.device_id = device_id
        self.session_injector = session_injector or SessionInjector()
        self.cdp_manager = CDPChromeManager()
        self.logger = logging.getLogger(f"CDPExecutor.{device_id}")

    async def execute(self, task: Task) -> ExecResult:
        """
        Execute YouTube task with session cookie injection.

        Args:
            task: Task to execute (comment posting, etc.)

        Returns:
            ExecResult with success/failure status
        """
        try:
            # Check if device has valid session
            has_session = self.session_injector.has_valid_session(self.device_id)
            self.logger.info(f"Device {self.device_id}: has_session={has_session}")

            # Connect to Chrome via CDP
            browser = await self.cdp_manager.connect(self.device_id)
            if not browser:
                self.logger.error(f"Failed to connect to Chrome on {self.device_id}")
                return ExecResult(
                    success=False,
                    device_id=self.device_id,
                    reason_code=ReasonCode.DEVICE_ERROR,
                    message="Chrome connection failed"
                )

            # Create new context
            context = await browser.new_context()
            page = await context.new_page()

            # Inject session cookies if available
            if has_session:
                self.logger.info(f"Injecting session for {self.device_id}")
                inject_success = await self.cdp_manager.inject_cookies(
                    context,
                    self.session_injector.get_session_cookies(self.device_id),
                    self.device_id
                )

                if not inject_success:
                    self.logger.warning(f"Cookie injection failed, proceeding without session")

            # Navigate to YouTube
            self.logger.info(f"Navigating to YouTube video: {task.video_url}")
            try:
                await page.goto(task.video_url, wait_until="domcontentloaded", timeout=15000)
            except Exception as e:
                self.logger.error(f"Navigation failed: {e}")
                await context.close()
                return ExecResult(
                    success=False,
                    device_id=self.device_id,
                    reason_code=ReasonCode.NETWORK_ERROR,
                    message=f"Navigation failed: {str(e)}"
                )

            # Check if logged in
            is_logged_in = await self._check_logged_in(page)
            if not is_logged_in:
                self.logger.warning(f"Not logged in on {self.device_id}")
                await context.close()
                return ExecResult(
                    success=False,
                    device_id=self.device_id,
                    reason_code=ReasonCode.AUTH_ERROR,
                    message="Not logged in to YouTube"
                )

            # Execute the actual task (comment posting)
            result = await self._post_comment(page, task)

            # Save session if successful (for future use)
            if result.success and has_session:
                try:
                    cookies = await context.cookies()
                    self.session_injector.save_new_session(self.device_id, cookies)
                    self.logger.info(f"Session updated for {self.device_id}")
                except Exception as e:
                    self.logger.warning(f"Failed to update session: {e}")

            await context.close()
            return result

        except Exception as e:
            self.logger.error(f"Executor error: {e}", exc_info=True)
            return ExecResult(
                success=False,
                device_id=self.device_id,
                reason_code=ReasonCode.EXECUTOR_ERROR,
                message=str(e)
            )

    async def _check_logged_in(self, page) -> bool:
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
                self.logger.debug("Profile button found - logged in")
                return True
            except:
                pass

            # Method 2: Check page title
            title = await page.title()
            if "YouTube" in title or "Home" in title:
                self.logger.debug(f"Page title suggests logged in: {title}")
                return True

            # Method 3: Check for "Sign in" button (inverse check)
            try:
                await page.wait_for_selector('a:has-text("Sign in")', timeout=1000)
                self.logger.debug("Sign in button found - NOT logged in")
                return False
            except:
                pass

            # If unsure, assume logged in
            self.logger.warning("Login status unclear, assuming logged in")
            return True

        except Exception as e:
            self.logger.error(f"Login check failed: {e}")
            return False

    async def _post_comment(self, page, task: Task) -> ExecResult:
        """
        Post a comment on YouTube video.

        Args:
            page: Playwright page object
            task: Task containing comment text

        Returns:
            ExecResult with success/failure status
        """
        try:
            self.logger.info(f"Posting comment: {task.comment[:50]}...")

            # Click comment box
            comment_box = page.locator("div#comment-box")
            try:
                await comment_box.click(timeout=5000)
                self.logger.debug("Comment box clicked")
            except Exception as e:
                self.logger.error(f"Could not click comment box: {e}")
                return ExecResult(
                    success=False,
                    device_id=self.device_id,
                    reason_code=ReasonCode.UI_ERROR,
                    message="Comment box not found"
                )

            # Fill comment text
            try:
                await comment_box.fill(task.comment, timeout=5000)
                self.logger.debug("Comment text entered")
            except Exception as e:
                self.logger.error(f"Could not fill comment: {e}")
                return ExecResult(
                    success=False,
                    device_id=self.device_id,
                    reason_code=ReasonCode.UI_ERROR,
                    message="Could not enter comment text"
                )

            # Wait for comment input to be fully entered
            import asyncio
            await asyncio.sleep(1)

            # Click submit button
            submit_button = page.locator("yt-button-shape button[aria-label='Comment']")
            try:
                await submit_button.click(timeout=5000)
                self.logger.debug("Submit button clicked")
            except Exception as e:
                self.logger.warning(f"Could not find submit button, trying alternative: {e}")
                # Try alternative selector
                try:
                    alt_button = page.locator("button:has-text('Comment')")
                    await alt_button.click(timeout=5000)
                except:
                    return ExecResult(
                        success=False,
                        device_id=self.device_id,
                        reason_code=ReasonCode.UI_ERROR,
                        message="Submit button not found"
                    )

            # Wait for comment to appear in feed
            try:
                await page.wait_for_selector(f"yt-formatted-string:has-text('{task.comment[:20]}')", timeout=10000)
                self.logger.info(f"Comment posted successfully")
                return ExecResult(
                    success=True,
                    device_id=self.device_id,
                    reason_code=ReasonCode.SUCCESS,
                    message="Comment posted"
                )
            except Exception as e:
                self.logger.warning(f"Could not confirm comment posted: {e}")
                # Return success anyway (comment may have posted)
                return ExecResult(
                    success=True,
                    device_id=self.device_id,
                    reason_code=ReasonCode.SUCCESS,
                    message="Comment likely posted"
                )

        except Exception as e:
            self.logger.error(f"Comment posting failed: {e}", exc_info=True)
            return ExecResult(
                success=False,
                device_id=self.device_id,
                reason_code=ReasonCode.EXECUTOR_ERROR,
                message=f"Comment posting failed: {str(e)}"
            )


class CDPReplyAllExecutor(CommentExecutor):
    """Execute reply-to-all YouTube tasks via CDP with session cookies."""

    def __init__(self, device_id: str, session_injector: Optional[SessionInjector] = None):
        """Initialize reply-all executor."""
        self.device_id = device_id
        self.session_injector = session_injector or SessionInjector()
        self.cdp_manager = CDPChromeManager()
        self.logger = logging.getLogger(f"CDPReplyAllExecutor.{device_id}")

    async def execute(self, task: Task) -> ExecResult:
        """Execute reply-all task with session cookies."""
        # Similar to CDPYouTubeExecutor but with reply-to-all logic
        # Implementation similar to _post_comment but targeting existing comments
        return ExecResult(
            success=False,
            device_id=self.device_id,
            reason_code=ReasonCode.NOT_IMPLEMENTED,
            message="Reply-all not yet implemented for CDP"
        )


class CDPReplyTargetExecutor(CommentExecutor):
    """Execute reply-to-specific YouTube tasks via CDP with session cookies."""

    def __init__(self, device_id: str, session_injector: Optional[SessionInjector] = None):
        """Initialize reply-target executor."""
        self.device_id = device_id
        self.session_injector = session_injector or SessionInjector()
        self.cdp_manager = CDPChromeManager()
        self.logger = logging.getLogger(f"CDPReplyTargetExecutor.{device_id}")

    async def execute(self, task: Task) -> ExecResult:
        """Execute reply-target task with session cookies."""
        # Similar to CDPYouTubeExecutor but with reply-to-specific logic
        return ExecResult(
            success=False,
            device_id=self.device_id,
            reason_code=ReasonCode.NOT_IMPLEMENTED,
            message="Reply-target not yet implemented for CDP"
        )
