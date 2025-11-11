"""
CDP Chrome Manager - Manages Chrome DevTools Protocol connections for Android devices

This module handles:
- Chrome CDP socket discovery on Android devices
- ADB port forwarding setup (tcp:port → localabstract:socket)
- Playwright browser connection lifecycle
- Session health monitoring and auto-recovery
- STEALTH MODE: Bot detection evasion for Google login
- SESSION INJECTION: Cookie-based authentication

Author: PhoneBoard Development Team
Created: 2025-01-06
Status: Week 1 PoC Implementation + Stealth Enhancements + Session Integration
"""

import asyncio
import subprocess
import json
import logging
import requests
import random
from typing import Optional, Dict, List
from datetime import datetime
from dataclasses import dataclass

from playwright.async_api import async_playwright, Browser, Page, Playwright, BrowserContext


logger = logging.getLogger(__name__)


@dataclass
class CDPConnectionInfo:
    """CDP connection information for a device"""
    device_id: str
    chrome_pid: int
    socket_name: str
    local_port: int
    cdp_url: str
    browser: Optional[Browser] = None
    connected_at: Optional[datetime] = None
    session_drops: int = 0


class ChromeSocketDiscovery:
    """Discover Chrome's CDP debugging socket on Android device"""

    def discover_socket(self, device_id: str) -> str:
        """
        Find Chrome's CDP socket with multi-step fallback chain

        Returns: Socket name (e.g., "chrome_devtools_remote_12345")
        Raises: SocketNotFoundError if socket cannot be discovered
        """
        logger.info(f"Device {device_id}: Discovering Chrome CDP socket...")

        # Method 1: Get Chrome's main process PID
        chrome_pid = self._get_chrome_main_pid(device_id)
        if chrome_pid:
            socket = f"chrome_devtools_remote_{chrome_pid}"
            if self._verify_socket_exists(device_id, socket):
                logger.info(f"Device {device_id}: Found socket {socket} (PID method)")
                return socket

        # Method 2: Search all chrome_devtools sockets
        all_sockets = self._list_chrome_sockets(device_id)
        if len(all_sockets) == 1:
            logger.info(f"Device {device_id}: Found single socket {all_sockets[0]}")
            return all_sockets[0]

        # Method 3: Filter by activity (active browser window)
        if len(all_sockets) > 1:
            logger.warning(f"Device {device_id}: Multiple sockets found, filtering by activity...")
            active_socket = self._find_active_socket(device_id, all_sockets)
            if active_socket:
                logger.info(f"Device {device_id}: Found active socket {active_socket}")
                return active_socket

        raise SocketNotFoundError(
            f"Could not discover Chrome CDP socket on device {device_id}. "
            f"Ensure Chrome is running with remote debugging enabled."
        )

    def _get_chrome_main_pid(self, device_id: str) -> Optional[int]:
        """Get PID of Chrome's main process (not WebViews or background services)"""
        try:
            result = self._adb_shell(device_id, "pidof com.android.chrome")
            if result:
                # May return multiple PIDs, take first (main process)
                pids = result.strip().split()
                return int(pids[0])
        except Exception as e:
            logger.debug(f"Device {device_id}: Could not get Chrome PID: {e}")
        return None

    def _verify_socket_exists(self, device_id: str, socket_name: str) -> bool:
        """Verify socket actually exists in /proc/net/unix"""
        try:
            result = self._adb_shell(device_id, f"cat /proc/net/unix | grep {socket_name}")
            return bool(result and socket_name in result)
        except Exception:
            return False

    def _list_chrome_sockets(self, device_id: str) -> List[str]:
        """List all Chrome DevTools sockets"""
        try:
            result = self._adb_shell(device_id, "grep -a chrome_devtools /proc/net/unix")
            sockets = []

            for line in result.split('\n'):
                if 'chrome_devtools_remote' in line:
                    # Extract socket name from line
                    parts = line.split()
                    socket = parts[-1] if parts else ""
                    if socket.startswith('@'):
                        socket = socket[1:]  # Remove @ prefix
                    if 'chrome_devtools_remote' in socket:
                        sockets.append(socket)

            return sockets
        except Exception as e:
            logger.debug(f"Device {device_id}: Error listing sockets: {e}")
            return []

    def _find_active_socket(self, device_id: str, sockets: List[str]) -> Optional[str]:
        """Find socket associated with active browser window"""
        try:
            # Get current focused app
            focused = self._adb_shell(device_id, "dumpsys activity | grep mFocusedActivity")

            if 'com.android.chrome' in focused:
                # Chrome is focused, return first socket (likely the main one)
                # TODO: Could test each socket with temporary connection
                return sockets[0] if sockets else None
        except Exception:
            pass

        return None

    def _adb_shell(self, device_id: str, command: str) -> str:
        """Execute ADB shell command and return output"""
        full_cmd = f'adb -s {device_id} shell "{command}"'
        result = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
        return result.stdout.strip()


class ADBPortForwardManager:
    """Manage ADB port forwarding for CDP connections"""

    def __init__(self):
        self.active_forwards: Dict[str, int] = {}  # device_id -> port

    def setup_forwarding(self, device_id: str, local_port: int, socket: str) -> bool:
        """
        Set up port forwarding: localhost:port → device:socket

        Example: localhost:9222 → chrome_devtools_remote_12345
        """
        # Remove existing forwarding (cleanup)
        self.remove_forwarding(device_id, local_port)

        # Set up new forwarding
        cmd = f"adb -s {device_id} forward tcp:{local_port} localabstract:{socket}"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            self.active_forwards[device_id] = local_port
            logger.info(f"Device {device_id}: Port forwarding {local_port} → {socket}")
            return True
        else:
            logger.error(f"Device {device_id}: Port forwarding failed: {result.stderr}")
            return False

    def verify_forwarding(self, device_id: str, local_port: int) -> bool:
        """Verify port forwarding is still active"""
        cmd = f"adb -s {device_id} forward --list"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        # Check if our port is in the list
        expected = f"{device_id} tcp:{local_port}"
        return expected in result.stdout

    def remove_forwarding(self, device_id: str, local_port: int):
        """Remove port forwarding (cleanup)"""
        cmd = f"adb -s {device_id} forward --remove tcp:{local_port}"
        subprocess.run(cmd, shell=True, capture_output=True)

        if device_id in self.active_forwards:
            del self.active_forwards[device_id]

    def remove_all_forwarding(self, device_id: str):
        """Remove all port forwardings for device"""
        cmd = f"adb -s {device_id} forward --remove-all"
        subprocess.run(cmd, shell=True, capture_output=True)
        logger.info(f"Device {device_id}: All port forwarding removed")

        if device_id in self.active_forwards:
            del self.active_forwards[device_id]


class CDPSessionMonitor:
    """Monitor CDP session health and detect silent drops"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.last_successful_action: Optional[datetime] = None
        self.health_check_interval = 30  # seconds

    async def is_session_alive(self, page: Page) -> bool:
        """
        Check if CDP session is responsive

        Codex's Warning: CDP sessions can silently drop without raising errors.
        This proactive check detects dead sessions before they cause hangs.
        """
        try:
            # Simple operation that should always succeed if session is alive
            await asyncio.wait_for(
                page.evaluate("() => true"),
                timeout=2.0
            )
            self.last_successful_action = datetime.now()
            return True

        except asyncio.TimeoutError:
            logger.warning(f"Device {self.device_id}: CDP session timeout (likely dropped)")
            return False

        except Exception as e:
            logger.error(f"Device {self.device_id}: CDP session error: {e}")
            return False

    async def execute_with_health_check(self, page: Page, action, timeout: float = 10.0):
        """
        Execute CDP action with health check wrapper

        Pre-checks session health, executes with timeout, attempts recovery on failure
        """
        # Pre-check: Verify session alive
        if not await self.is_session_alive(page):
            raise CDPSessionDropError(f"Device {self.device_id}: Session not alive before action")

        # Execute action with timeout
        try:
            result = await asyncio.wait_for(action(), timeout=timeout)
            self.last_successful_action = datetime.now()
            return result

        except asyncio.TimeoutError:
            logger.error(f"Device {self.device_id}: Action timeout, session likely dropped")
            raise CDPSessionDropError(f"Action timed out after {timeout}s")


class StealthMode:
    """
    Bot Detection Evasion for CDP-based Google Login

    Implements advanced stealth techniques to make Playwright connections
    undetectable to Google's anti-automation systems.

    Evasion Techniques:
    1. User-Agent and Client Hints fixing
    2. WebDriver detection removal
    3. CDP runtime flag hiding
    4. Natural event simulation (typing, clicking)
    5. Behavioral humanization (random delays, variable speed)
    """

    @staticmethod
    async def apply_stealth_mode(page: Page, device_id: str):
        """
        Apply complete stealth mode to page

        This must be called immediately after page creation and before
        any navigation to ensure all stealth patches are in place.

        Args:
            page: Playwright page instance
            device_id: Android device serial (for logging)
        """
        logger.info(f"Device {device_id}: Applying stealth mode...")

        # Evasion 1: Remove WebDriver detection flags
        await StealthMode._remove_webdriver_flags(page)

        # Evasion 2: Fix User-Agent and Client Hints
        await StealthMode._fix_user_agent(page)

        # Evasion 3: Fix navigator properties
        await StealthMode._fix_navigator_properties(page)

        # Evasion 4: Hide automation indicators
        await StealthMode._hide_automation_indicators(page)

        logger.info(f"Device {device_id}: Stealth mode applied successfully")

    @staticmethod
    async def _remove_webdriver_flags(page: Page):
        """
        Remove navigator.webdriver flag and CDP detection

        Google checks:
        - navigator.webdriver === true (direct indicator)
        - window.chrome.runtime (CDP-specific)
        """
        await page.evaluate("""
            () => {
                // Evasion: Remove webdriver flag
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => false,
                    configurable: true
                });

                // Evasion: Hide CDP runtime
                delete window.chrome.runtime;

                console.log('[STEALTH] WebDriver flags removed');
            }
        """)
        logger.debug("  ✓ WebDriver flags removed")

    @staticmethod
    async def _fix_user_agent(page: Page):
        """
        Fix User-Agent to match real mobile Chrome

        Google validates:
        - User-Agent string format
        - Chrome version consistency
        - Mobile device indicators
        """
        # Mobile Chrome 108 User-Agent for Android 9
        mobile_ua = (
            "Mozilla/5.0 (Linux; Android 9; SM-G9550) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/108.0.5359.128 Mobile Safari/537.36"
        )

        await page.set_extra_http_headers({
            'User-Agent': mobile_ua
        })

        # Override navigator.userAgent via JavaScript
        await page.evaluate(f"""
            () => {{
                Object.defineProperty(navigator, 'userAgent', {{
                    get: () => '{mobile_ua}',
                    configurable: true
                }});

                console.log('[STEALTH] User-Agent fixed:', navigator.userAgent);
            }}
        """)
        logger.debug(f"  ✓ User-Agent set to Chrome 108 Mobile")

    @staticmethod
    async def _fix_navigator_properties(page: Page):
        """
        Fix navigator properties to match real Android Chrome

        Google checks:
        - navigator.platform (must be "Linux armv8l" for Android)
        - navigator.vendor (must be "Google Inc.")
        - navigator.languages (realistic language preferences)
        - navigator.hardwareConcurrency (realistic CPU count)
        """
        await page.evaluate("""
            () => {
                // Evasion: Fix platform
                Object.defineProperty(navigator, 'platform', {
                    get: () => 'Linux armv8l',
                    configurable: true
                });

                // Evasion: Fix vendor
                Object.defineProperty(navigator, 'vendor', {
                    get: () => 'Google Inc.',
                    configurable: true
                });

                // Evasion: Fix languages (realistic preferences)
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['en-US', 'en', 'ko-KR', 'ko'],
                    configurable: true
                });

                // Evasion: Fix hardware concurrency (8 cores = Samsung Galaxy S8+)
                Object.defineProperty(navigator, 'hardwareConcurrency', {
                    get: () => 8,
                    configurable: true
                });

                // Evasion: Add mobile-specific properties
                Object.defineProperty(navigator, 'maxTouchPoints', {
                    get: () => 5,
                    configurable: true
                });

                console.log('[STEALTH] Navigator properties fixed');
                console.log('  Platform:', navigator.platform);
                console.log('  Vendor:', navigator.vendor);
                console.log('  Languages:', navigator.languages);
                console.log('  Hardware Concurrency:', navigator.hardwareConcurrency);
                console.log('  Max Touch Points:', navigator.maxTouchPoints);
            }
        """)
        logger.debug("  ✓ Navigator properties fixed")

    @staticmethod
    async def _hide_automation_indicators(page: Page):
        """
        Hide various automation detection indicators

        Google checks:
        - window.callPhantom (PhantomJS)
        - window._phantom (PhantomJS)
        - window.domAutomation (Selenium)
        - window.domAutomationController (Selenium)
        - Presence of automation extensions
        """
        await page.evaluate("""
            () => {
                // Evasion: Remove PhantomJS indicators
                delete window.callPhantom;
                delete window._phantom;

                // Evasion: Remove Selenium indicators
                delete window.domAutomation;
                delete window.domAutomationController;

                // Evasion: Override chrome object
                window.chrome = {
                    app: {},
                    runtime: {}
                };

                // Evasion: Fix permissions query (automation detection)
                const originalQuery = window.navigator.permissions.query;
                window.navigator.permissions.query = (parameters) => (
                    parameters.name === 'notifications' ?
                        Promise.resolve({ state: Notification.permission }) :
                        originalQuery(parameters)
                );

                console.log('[STEALTH] Automation indicators hidden');
            }
        """)
        logger.debug("  ✓ Automation indicators hidden")

    @staticmethod
    async def human_type(page: Page, selector: str, text: str, device_id: str):
        """
        Type text character-by-character with human-like timing

        Evasion: Random delays between keystrokes (50-150ms)
        Behavior: Mimics real human typing speed variability

        Args:
            page: Playwright page
            selector: Element selector (CSS, XPath, etc.)
            text: Text to type
            device_id: Device ID for logging
        """
        logger.debug(f"Device {device_id}: Human typing '{text[:20]}...'")

        element = await page.wait_for_selector(selector, timeout=10000)
        await element.click()  # Focus the input

        # Wait a bit before starting to type (human hesitation)
        await asyncio.sleep(random.uniform(0.3, 0.8))

        for char in text:
            await element.type(char)
            # Random delay between keystrokes (50-150ms)
            delay = random.uniform(0.05, 0.15)
            await asyncio.sleep(delay)

        logger.debug(f"Device {device_id}: Typing complete ({len(text)} chars)")

    @staticmethod
    async def human_click(page: Page, selector: str, device_id: str):
        """
        Click element with human-like behavior

        Evasion: Realistic pointer events with movement
        Behavior: Move mouse to element before clicking

        Args:
            page: Playwright page
            selector: Element selector
            device_id: Device ID for logging
        """
        logger.debug(f"Device {device_id}: Human clicking '{selector}'")

        element = await page.wait_for_selector(selector, timeout=10000)

        # Get element bounding box
        box = await element.bounding_box()
        if not box:
            logger.warning(f"Device {device_id}: Element has no bounding box, using direct click")
            await element.click()
            return

        # Calculate center with slight randomness (human doesn't click exact center)
        x = box['x'] + box['width'] / 2 + random.uniform(-5, 5)
        y = box['y'] + box['height'] / 2 + random.uniform(-5, 5)

        # Move mouse to element (creates realistic pointer trail)
        await page.mouse.move(x, y)
        await asyncio.sleep(random.uniform(0.1, 0.3))

        # Click with realistic timing
        await page.mouse.down()
        await asyncio.sleep(random.uniform(0.05, 0.15))  # Click duration
        await page.mouse.up()

        logger.debug(f"Device {device_id}: Click complete at ({x:.0f}, {y:.0f})")

    @staticmethod
    async def human_pause(min_seconds: float = 1.0, max_seconds: float = 3.0):
        """
        Pause with random duration (human reading/thinking time)

        Evasion: Variable delays prevent pattern detection
        Behavior: Mimics human hesitation and reading time

        Args:
            min_seconds: Minimum pause duration
            max_seconds: Maximum pause duration
        """
        delay = random.uniform(min_seconds, max_seconds)
        logger.debug(f"Human pause: {delay:.2f}s")
        await asyncio.sleep(delay)


class CDPChromeManager:
    """
    Main CDP Chrome Manager - Orchestrates all CDP operations

    Responsibilities:
    - Socket discovery
    - Port forwarding setup
    - Playwright browser connection
    - Session lifecycle management
    - Health monitoring
    - STEALTH MODE: Bot detection evasion
    - SESSION INJECTION: Cookie-based authentication
    """

    BASE_PORT = 9222
    MAX_DEVICES = 16

    def __init__(self):
        self.socket_discovery = ChromeSocketDiscovery()
        self.port_manager = ADBPortForwardManager()
        self.connections: Dict[str, CDPConnectionInfo] = {}
        self.playwright: Optional[Playwright] = None
        self.device_ports: Dict[str, int] = {}  # device_id -> allocated port
        self.allocated_ports: set = set()
        self.stealth_enabled = True  # Enable stealth mode by default

    async def initialize_playwright(self):
        """Initialize Playwright instance (call once at startup)"""
        if not self.playwright:
            self.playwright = await async_playwright().start()
            logger.info("Playwright initialized")

    async def setup_device(self, device_id: str, device_index: int = 0, stealth: bool = True) -> CDPConnectionInfo:
        """
        Complete setup for a device (Week 1 PoC implementation + Stealth + Session)

        Steps:
        1. Discover Chrome CDP socket
        2. Allocate unique port
        3. Set up port forwarding
        4. Connect Playwright browser
        5. Create session monitor
        6. Apply stealth mode (if enabled)

        Args:
            device_id: Android device serial number
            device_index: Device index (0-15) for port allocation
            stealth: Enable bot detection evasion (default: True)

        Returns:
            CDPConnectionInfo with active connection
        """
        logger.info(f"Device {device_id}: Starting CDP setup...")
        self.stealth_enabled = stealth

        # Step 1: Discover CDP socket
        socket_name = self.socket_discovery.discover_socket(device_id)

        # Extract PID from socket name (if present)
        # socket_name can be:
        # - "chrome_devtools_remote_12345" (with PID)
        # - "chrome_devtools_remote" (generic, no PID)
        try:
            pid_part = socket_name.split('_')[-1]
            chrome_pid = int(pid_part) if pid_part.isdigit() else 0
        except (ValueError, IndexError):
            chrome_pid = 0  # No PID available

        # Step 2: Allocate port
        local_port = self._allocate_port(device_id, device_index)

        # Step 3: Set up port forwarding
        success = self.port_manager.setup_forwarding(device_id, local_port, socket_name)
        if not success:
            raise CDPSetupError(f"Device {device_id}: Port forwarding setup failed")

        # Step 4: Connect Playwright
        cdp_url = f"http://localhost:{local_port}"
        browser = await self._connect_playwright(device_id, cdp_url)

        # Step 5: Create connection info
        connection_info = CDPConnectionInfo(
            device_id=device_id,
            chrome_pid=chrome_pid,
            socket_name=socket_name,
            local_port=local_port,
            cdp_url=cdp_url,
            browser=browser,
            connected_at=datetime.now(),
            session_drops=0
        )

        self.connections[device_id] = connection_info
        logger.info(f"Device {device_id}: CDP setup complete ✅")
        logger.info(f"  - Socket: {socket_name}")
        logger.info(f"  - Port: {local_port}")
        logger.info(f"  - CDP URL: {cdp_url}")
        logger.info(f"  - Stealth: {'ENABLED' if stealth else 'DISABLED'}")

        return connection_info

    async def _connect_playwright(self, device_id: str, cdp_url: str) -> Browser:
        """Connect Playwright to Chrome via CDP"""
        if not self.playwright:
            await self.initialize_playwright()

        try:
            logger.info(f"Device {device_id}: Connecting Playwright to {cdp_url}...")
            logger.info(f"Device {device_id}: Verifying CDP endpoint accessibility...")

            # First verify endpoint is accessible (quick HTTP check)
            import requests
            try:
                r = requests.get(f"{cdp_url}/json/version", timeout=5)
                logger.info(f"Device {device_id}: CDP endpoint accessible (status {r.status_code})")
                logger.info(f"Device {device_id}: Chrome version: {r.json().get('Browser', 'Unknown')}")
            except Exception as e:
                logger.warning(f"Device {device_id}: CDP endpoint check failed: {e}")

            # Connect with timeout
            logger.info(f"Device {device_id}: Initiating Playwright CDP connection...")
            browser = await asyncio.wait_for(
                self.playwright.chromium.connect_over_cdp(
                    endpoint_url=cdp_url,
                    timeout=30000  # 30 second timeout for connection
                ),
                timeout=35.0  # Overall timeout (slightly longer than Playwright's)
            )
            logger.info(f"Device {device_id}: Playwright connected successfully")
            return browser

        except asyncio.TimeoutError:
            logger.error(f"Device {device_id}: Playwright connection timed out after 35 seconds")
            raise CDPConnectionError(f"Connection to {cdp_url} timed out")
        except Exception as e:
            logger.error(f"Device {device_id}: Playwright connection failed: {e}")
            raise CDPConnectionError(f"Failed to connect to {cdp_url}: {e}")

    async def reconnect(self, device_id: str):
        """
        Reconnect CDP session after drop or crash

        Recovery procedure:
        1. Close dead browser connection
        2. Re-discover socket (might have changed if Chrome restarted)
        3. Re-establish port forwarding
        4. Reconnect Playwright
        """
        logger.info(f"Device {device_id}: Reconnecting CDP session...")

        conn = self.connections.get(device_id)
        if not conn:
            raise ValueError(f"Device {device_id}: No existing connection info")

        # Step 1: Close dead connection
        try:
            if conn.browser:
                await conn.browser.close()
        except Exception:
            pass  # Already dead

        # Step 2: Re-discover socket
        socket_name = self.socket_discovery.discover_socket(device_id)
        chrome_pid = int(socket_name.split('_')[-1])

        # Step 3: Re-establish port forwarding
        self.port_manager.setup_forwarding(device_id, conn.local_port, socket_name)

        # Step 4: Reconnect Playwright
        browser = await self._connect_playwright(device_id, conn.cdp_url)

        # Update connection info
        conn.chrome_pid = chrome_pid
        conn.socket_name = socket_name
        conn.browser = browser
        conn.connected_at = datetime.now()
        conn.session_drops += 1

        logger.info(f"Device {device_id}: Reconnection complete (drops: {conn.session_drops})")

    async def inject_cookies(
        self,
        context: BrowserContext,
        cookies: List[Dict],
        device_id: str
    ) -> bool:
        """
        Inject saved session cookies into browser context before navigation.

        This method handles cookie format normalization and validation to ensure
        compatibility with Playwright's add_cookies() API.

        Args:
            context: Playwright BrowserContext instance
            cookies: List of cookie dictionaries (standard Playwright format)
            device_id: Device serial number (for logging)

        Returns:
            bool: True if cookies injected successfully, False otherwise

        Example:
            >>> cookies = session_manager.load_session(device_id)
            >>> context = await browser.new_context()
            >>> success = await cdp_manager.inject_cookies(context, cookies, device_id)
        """
        if not cookies:
            logger.warning(f"Device {device_id}: No cookies to inject")
            return False

        try:
            logger.info(f"Device {device_id}: Injecting {len(cookies)} cookies...")

            # Normalize cookies for Playwright
            normalized_cookies = []
            for cookie in cookies:
                # Skip cookies with invalid fields
                if not all(k in cookie for k in ['name', 'value']):
                    logger.warning(
                        f"Device {device_id}: Skipping invalid cookie (missing name/value): {cookie}"
                    )
                    continue

                # Create normalized copy (remove fields Playwright doesn't accept)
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
                    try:
                        if isinstance(cookie['expires'], (int, float)):
                            normalized_cookie['expiry'] = int(cookie['expires'])
                    except (ValueError, TypeError):
                        logger.debug(
                            f"Device {device_id}: Skipping invalid expiry for cookie {cookie['name']}"
                        )

                normalized_cookies.append(normalized_cookie)

            # Inject all normalized cookies
            if normalized_cookies:
                await context.add_cookies(normalized_cookies)
                logger.info(
                    f"Device {device_id}: Successfully injected {len(normalized_cookies)}/{len(cookies)} cookies"
                )
                return True
            else:
                logger.warning(
                    f"Device {device_id}: No valid cookies to inject after normalization"
                )
                return False

        except Exception as e:
            logger.error(
                f"Device {device_id}: Cookie injection failed: {e.__class__.__name__}: {e}"
            )
            return False

    async def get_page(self, device_id: str, apply_stealth: bool = None) -> Page:
        """
        Get a Playwright page for the device with optional stealth mode

        Returns first available page or creates new one.
        Automatically applies stealth mode if enabled.

        Args:
            device_id: Device serial number
            apply_stealth: Override stealth setting (None = use default)

        Returns:
            Playwright Page with stealth mode applied (if enabled)
        """
        conn = self.connections.get(device_id)
        if not conn or not conn.browser:
            raise ValueError(f"Device {device_id}: Not connected, call setup_device() first")

        # Determine if stealth should be applied
        use_stealth = apply_stealth if apply_stealth is not None else self.stealth_enabled

        # Try to get existing page
        contexts = conn.browser.contexts
        if contexts:
            pages = contexts[0].pages
            if pages:
                page = pages[0]
                if use_stealth:
                    await StealthMode.apply_stealth_mode(page, device_id)
                return page

        # No existing page, create new context + page
        context = await conn.browser.new_context()
        page = await context.new_page()

        # Apply stealth mode to new page
        if use_stealth:
            await StealthMode.apply_stealth_mode(page, device_id)

        return page

    def _allocate_port(self, device_id: str, device_index: int) -> int:
        """Allocate unique port for device"""
        if device_id in self.device_ports:
            return self.device_ports[device_id]

        # Calculate port from device index
        port = self.BASE_PORT + device_index

        if port in self.allocated_ports:
            # Port collision, find next available
            for i in range(self.MAX_DEVICES):
                candidate = self.BASE_PORT + i
                if candidate not in self.allocated_ports:
                    port = candidate
                    break
            else:
                raise PortExhaustionError("No available ports for CDP forwarding")

        self.device_ports[device_id] = port
        self.allocated_ports.add(port)
        return port

    async def cleanup(self, device_id: str):
        """Clean up CDP connection for device"""
        logger.info(f"Device {device_id}: Cleaning up CDP connection...")

        conn = self.connections.get(device_id)
        if conn:
            # Close browser
            if conn.browser:
                try:
                    await conn.browser.close()
                except Exception as e:
                    logger.debug(f"Device {device_id}: Error closing browser: {e}")

            # Remove port forwarding
            self.port_manager.remove_all_forwarding(device_id)

            # Release port
            if conn.local_port in self.allocated_ports:
                self.allocated_ports.remove(conn.local_port)
            if device_id in self.device_ports:
                del self.device_ports[device_id]

            # Remove connection info
            del self.connections[device_id]

        logger.info(f"Device {device_id}: Cleanup complete")

    async def cleanup_all(self):
        """Clean up all CDP connections"""
        for device_id in list(self.connections.keys()):
            await self.cleanup(device_id)

        if self.playwright:
            await self.playwright.stop()
            self.playwright = None

        logger.info("All CDP connections cleaned up")


# Custom Exceptions

class SocketNotFoundError(Exception):
    """Chrome CDP socket not found on device"""
    pass


class CDPSetupError(Exception):
    """Error during CDP setup"""
    pass


class CDPConnectionError(Exception):
    """Error connecting to CDP endpoint"""
    pass


class CDPSessionDropError(Exception):
    """CDP session dropped or became unresponsive"""
    pass


class PortExhaustionError(Exception):
    """No available ports for CDP forwarding"""
    pass
