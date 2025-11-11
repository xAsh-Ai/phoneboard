"""
Session Injection Helper - Centralized session management for CDP automation

Provides unified session injection logic across all executors, with automatic
fallback to manual login when sessions are unavailable or invalid.

Features:
- Session validation before injection
- Cookie format normalization for Playwright
- Graceful fallback to auto-login
- Comprehensive logging of all session operations
- Support for multiple browser contexts

Author: PhoneBoard Team
Created: 2025-11-06
"""

from __future__ import annotations

import logging
from typing import Optional, List, Dict

from playwright.async_api import BrowserContext


class SessionInjector:
    """
    Helper class for session injection across CDP executors.

    Centralizes all session management logic to ensure consistent behavior
    across different automation executors (CDP, Hybrid, etc.)

    Example:
        >>> injector = SessionInjector()
        >>> if injector.has_valid_session("device_001"):
        ...     cookies = injector.get_session_cookies("device_001")
        ...     await injector.inject_for_context(context, "device_001")
    """

    def __init__(self):
        """Initialize session injector with SessionManager"""
        from src.youtube.session_manager import SessionManager

        self.session_manager = SessionManager()
        self.logger = logging.getLogger(__name__)

        self.logger.info("SessionInjector initialized")

    def has_valid_session(self, device_id: str) -> bool:
        """
        Check if device has a valid saved session.

        Args:
            device_id: Device serial number

        Returns:
            bool: True if valid session exists and can be loaded

        Example:
            >>> if injector.has_valid_session("98891948"):
            ...     print("Session available, will skip login")
        """
        try:
            is_valid = self.session_manager.validate_session(device_id)

            if is_valid:
                self.logger.info(f"[{device_id}] Valid session found")
            else:
                self.logger.info(f"[{device_id}] No valid session found")

            return is_valid

        except Exception as e:
            self.logger.error(f"[{device_id}] Session validation error: {e}")
            return False

    def get_session_cookies(self, device_id: str) -> Optional[List[Dict]]:
        """
        Get cookies for device.

        Args:
            device_id: Device serial number

        Returns:
            List of cookie dictionaries if successful, None if unavailable

        Example:
            >>> cookies = injector.get_session_cookies("98891948")
            >>> if cookies:
            ...     print(f"Loaded {len(cookies)} cookies")
        """
        try:
            cookies = self.session_manager.load_session(device_id)

            if cookies:
                self.logger.info(
                    f"[{device_id}] Loaded {len(cookies)} cookies from session"
                )
            else:
                self.logger.warning(
                    f"[{device_id}] No cookies available (session may be corrupted)"
                )

            return cookies

        except Exception as e:
            self.logger.error(f"[{device_id}] Failed to load session: {e}")
            return None

    async def inject_for_context(
        self,
        context: BrowserContext,
        device_id: str
    ) -> bool:
        """
        Inject saved session cookies into Playwright browser context.

        This method handles cookie format normalization and validation
        to ensure compatibility with Playwright's add_cookies() API.

        Args:
            context: Playwright BrowserContext instance
            device_id: Device serial number

        Returns:
            bool: True if cookies injected successfully, False otherwise

        Example:
            >>> context = await browser.new_context()
            >>> if await injector.inject_for_context(context, "98891948"):
            ...     print("Session restored, no login needed")
        """
        cookies = self.get_session_cookies(device_id)

        if not cookies:
            self.logger.warning(
                f"[{device_id}] No cookies to inject, will need to login"
            )
            return False

        try:
            # Normalize cookies for Playwright
            normalized_cookies = self._normalize_cookies(cookies)

            # Inject all cookies into context
            await context.add_cookies(normalized_cookies)

            self.logger.info(
                f"[{device_id}] Successfully injected {len(normalized_cookies)} cookies"
            )

            return True

        except Exception as e:
            self.logger.error(
                f"[{device_id}] Failed to inject cookies: {e.__class__.__name__}: {e}"
            )
            return False

    def _normalize_cookies(self, cookies: List[Dict]) -> List[Dict]:
        """
        Normalize cookie format for Playwright compatibility.

        Playwright's add_cookies() has specific requirements:
        - Must have 'name' and 'value'
        - Cannot have 'expires' (use 'expiry' instead)
        - Cannot have 'session' flag
        - Must have 'domain' (defaults to .google.com if missing)

        Args:
            cookies: Raw cookie list from SessionManager

        Returns:
            List of normalized cookie dictionaries
        """
        normalized = []

        for cookie in cookies:
            # Skip invalid cookies
            if not all(k in cookie for k in ['name', 'value']):
                self.logger.warning(
                    f"Skipping invalid cookie (missing name/value): {cookie}"
                )
                continue

            # Create normalized copy
            normalized_cookie = {
                'name': cookie['name'],
                'value': cookie['value'],
                'domain': cookie.get('domain', '.google.com'),
                'path': cookie.get('path', '/'),
            }

            # Add optional fields (Playwright-compatible)
            if 'secure' in cookie:
                normalized_cookie['secure'] = cookie['secure']

            if 'httpOnly' in cookie:
                normalized_cookie['httpOnly'] = cookie['httpOnly']

            if 'sameSite' in cookie:
                normalized_cookie['sameSite'] = cookie['sameSite']

            # Handle expiry (convert 'expires' to 'expiry' if present)
            if 'expiry' in cookie:
                normalized_cookie['expiry'] = cookie['expiry']
            elif 'expires' in cookie:
                # Convert timestamp to epoch seconds if needed
                try:
                    if isinstance(cookie['expires'], (int, float)):
                        normalized_cookie['expiry'] = int(cookie['expires'])
                except (ValueError, TypeError):
                    # Skip invalid expiry
                    pass

            normalized.append(normalized_cookie)

        self.logger.debug(f"Normalized {len(normalized)}/{len(cookies)} cookies")

        return normalized

    def fallback_to_auto_login(self, device_id: str) -> bool:
        """
        Fallback to automatic login if session unavailable.

        This method determines whether to proceed with auto-login
        when session injection fails or no session exists.

        Args:
            device_id: Device serial number

        Returns:
            bool: True to continue with auto-login, False to skip device

        Example:
            >>> if not injector.has_valid_session("98891948"):
            ...     if injector.fallback_to_auto_login("98891948"):
            ...         # Proceed with auto-login flow
            ...         pass
        """
        self.logger.warning(
            f"[{device_id}] No valid session available, "
            "falling back to auto-login..."
        )

        # Return True to continue with auto-login
        # Could add additional logic here:
        # - Check if auto-login is enabled
        # - Check device capabilities
        # - Implement retry limits, etc.

        return True

    def save_new_session(
        self,
        device_id: str,
        cookies: List[Dict]
    ) -> bool:
        """
        Save new session after successful login.

        Call this method after a successful auto-login to persist
        the session for future use.

        Args:
            device_id: Device serial number
            cookies: List of cookie dictionaries from browser

        Returns:
            bool: True if session saved successfully

        Example:
            >>> # After successful login
            >>> cookies = await page.context.cookies()
            >>> injector.save_new_session("98891948", cookies)
        """
        try:
            success = self.session_manager.save_session(device_id, cookies)

            if success:
                self.logger.info(
                    f"[{device_id}] New session saved with {len(cookies)} cookies"
                )
            else:
                self.logger.error(
                    f"[{device_id}] Failed to save new session"
                )

            return success

        except Exception as e:
            self.logger.error(
                f"[{device_id}] Error saving session: {e}"
            )
            return False

    def invalidate_session(self, device_id: str) -> bool:
        """
        Delete invalid or expired session.

        Call this when a session fails to work (e.g., gets logged out
        during automation) to force auto-login next time.

        Args:
            device_id: Device serial number

        Returns:
            bool: True if session deleted successfully

        Example:
            >>> # If session cookies don't work
            >>> injector.invalidate_session("98891948")
        """
        try:
            success = self.session_manager.delete_session(device_id)

            if success:
                self.logger.info(
                    f"[{device_id}] Session invalidated and deleted"
                )
            else:
                self.logger.warning(
                    f"[{device_id}] No session to delete"
                )

            return success

        except Exception as e:
            self.logger.error(
                f"[{device_id}] Error deleting session: {e}"
            )
            return False

    def get_session_info(self, device_id: str) -> Optional[Dict]:
        """
        Get metadata about device's session.

        Args:
            device_id: Device serial number

        Returns:
            Dict with session metadata, or None if no session exists

        Example:
            >>> info = injector.get_session_info("98891948")
            >>> if info:
            ...     print(f"Session saved at: {info['created_at']}")
        """
        try:
            metadata = self.session_manager.get_session_metadata(device_id)

            if metadata:
                self.logger.debug(
                    f"[{device_id}] Session info: {metadata['file_size']} bytes, "
                    f"valid={metadata['is_valid']}"
                )

            return metadata

        except Exception as e:
            self.logger.error(
                f"[{device_id}] Error getting session info: {e}"
            )
            return None


# Convenience factory function
def create_session_injector() -> SessionInjector:
    """
    Factory function to create SessionInjector instance.

    Returns:
        Configured SessionInjector instance

    Example:
        >>> from src.core.session_injector import create_session_injector
        >>> injector = create_session_injector()
    """
    return SessionInjector()


if __name__ == "__main__":
    # Example usage
    import asyncio
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    async def test_session_injector():
        """Test session injection workflow"""
        print("\n=== SessionInjector Test ===\n")

        injector = SessionInjector()
        test_device_id = "test_device_001"

        # Test 1: Check for existing session
        print("1. Checking for existing session...")
        has_session = injector.has_valid_session(test_device_id)
        print(f"   Result: {has_session}\n")

        # Test 2: Create test cookies
        test_cookies = [
            {
                "name": "SID",
                "value": "test_sid_12345",
                "domain": ".youtube.com",
                "path": "/",
                "secure": True,
                "httpOnly": False
            },
            {
                "name": "HSID",
                "value": "test_hsid_67890",
                "domain": ".youtube.com",
                "path": "/",
                "secure": True,
                "httpOnly": True
            }
        ]

        # Test 3: Save new session
        print("2. Saving test session...")
        saved = injector.save_new_session(test_device_id, test_cookies)
        print(f"   Result: {saved}\n")

        # Test 4: Get session info
        print("3. Getting session metadata...")
        info = injector.get_session_info(test_device_id)
        if info:
            print(f"   File size: {info['file_size']} bytes")
            print(f"   Valid: {info['is_valid']}")
            print(f"   Created: {info['created_at']}\n")

        # Test 5: Get cookies
        print("4. Loading session cookies...")
        cookies = injector.get_session_cookies(test_device_id)
        if cookies:
            print(f"   Loaded {len(cookies)} cookies")
            print(f"   First cookie: {cookies[0]['name']}\n")

        # Test 6: Cleanup
        print("5. Invalidating session...")
        deleted = injector.invalidate_session(test_device_id)
        print(f"   Result: {deleted}\n")

        print("=== Test Complete ===\n")

    # Run test
    asyncio.run(test_session_injector())
