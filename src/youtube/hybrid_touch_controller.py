"""
Hybrid Touch Controller - Intelligent routing between CDP and ADB for UI interaction

Decision Tree:
1. Detect element context (WebView vs Native Android UI)
2. Try Playwright CDP (if in WebView)
3. Fallback to ADB UI Automator (if CDP fails or native UI)
4. Fallback to hardcoded coordinates (last resort)

This hybrid approach combines the strengths of:
- CDP: Full DOM access for web content, no bot detection
- ADB: Native Android UI detection, system dialogs
- Coordinates: Universal fallback when nothing else works

Author: PhoneBoard Development Team
Created: 2025-01-06
Status: Week 3 Implementation
"""

import asyncio
import subprocess
import time
import random
from typing import Optional, Tuple, List, Dict, Union
from dataclasses import dataclass
from enum import Enum
import logging

from playwright.async_api import Page, Locator


logger = logging.getLogger(__name__)


class ElementContext(Enum):
    """Element context type"""
    WEBVIEW = "webview"  # Web content inside browser
    NATIVE_UI = "native_ui"  # Android native UI elements
    UNKNOWN = "unknown"  # Cannot determine


class TouchMethod(Enum):
    """Touch execution method"""
    CDP = "cdp"  # Playwright CDP
    ADB_UI_AUTOMATOR = "adb_ui_automator"  # ADB UI Automator
    COORDINATES = "coordinates"  # Hardcoded coordinates


@dataclass
class TouchResult:
    """Result of touch action"""
    success: bool
    method_used: TouchMethod
    duration: float  # seconds
    error: Optional[str] = None
    fallback_triggered: bool = False


class ElementLocationDetector:
    """Detect whether element is in WebView or Native UI"""

    def __init__(self, device_id: str):
        self.device_id = device_id

    def detect_context(self, element_identifier: str) -> ElementContext:
        """
        Detect if element is in WebView or Native Android UI

        Args:
            element_identifier: Element descriptor (CDP selector or ADB resource-id)

        Returns:
            ElementContext.WEBVIEW or ElementContext.NATIVE_UI
        """
        # Heuristic-based detection:

        # CDP selectors (typically web content)
        if any(indicator in element_identifier for indicator in [
            "text=", "css=", "[", ".", "#",  # CSS-like selectors
            "button", "input", "div", "span",  # HTML tags
            "aria-label", "placeholder"  # Web attributes
        ]):
            return ElementContext.WEBVIEW

        # ADB resource-ids (typically native UI)
        if any(indicator in element_identifier for indicator in [
            "resource-id", "content-desc",  # ADB attributes
            "android:", "com.android.chrome",  # Android package identifiers
            "text=", "class="  # ADB selectors
        ]):
            return ElementContext.NATIVE_UI

        # Default: Try WebView first (most common in Google login flow)
        return ElementContext.WEBVIEW

    def is_browser_chrome(self, element_identifier: str) -> bool:
        """Check if element is browser chrome (address bar, toolbar)"""
        browser_chrome_indicators = [
            "toolbar", "address_bar", "location_bar",
            "bookmark", "menu", "tabs", "reload"
        ]
        return any(ind in element_identifier.lower() for ind in browser_chrome_indicators)


class PlaywrightTouchExecutor:
    """Execute touch actions via Playwright CDP"""

    def __init__(self, page: Page):
        self.page = page

    async def click(
        self,
        selector: str,
        humanize: bool = True,
        timeout: float = 10.0
    ) -> TouchResult:
        """
        Click element via CDP

        Args:
            selector: Playwright selector (text=, css=, etc.)
            humanize: Add human-like delays and offsets
            timeout: Action timeout in seconds
        """
        start_time = time.time()

        try:
            # Locate element
            element = self.page.locator(selector).first

            # Wait for element to be visible
            await element.wait_for(state="visible", timeout=timeout * 1000)

            if humanize:
                # Human-like behavior: random delay before click
                await asyncio.sleep(random.uniform(0.1, 0.3))

                # Get element bounding box for random offset
                box = await element.bounding_box()
                if box:
                    # Click at random position within element (not center)
                    offset_x = random.uniform(0.2, 0.8) * box["width"]
                    offset_y = random.uniform(0.2, 0.8) * box["height"]

                    await self.page.mouse.click(
                        box["x"] + offset_x,
                        box["y"] + offset_y
                    )
                else:
                    # No bounding box, use standard click
                    await element.click(timeout=timeout * 1000)
            else:
                # Standard click (no humanization)
                await element.click(timeout=timeout * 1000)

            duration = time.time() - start_time
            logger.debug(f"CDP click succeeded: {selector} ({duration:.2f}s)")

            return TouchResult(
                success=True,
                method_used=TouchMethod.CDP,
                duration=duration
            )

        except Exception as e:
            duration = time.time() - start_time
            logger.warning(f"CDP click failed: {selector} - {e}")

            return TouchResult(
                success=False,
                method_used=TouchMethod.CDP,
                duration=duration,
                error=str(e)
            )

    async def type_text(
        self,
        selector: str,
        text: str,
        humanize: bool = True,
        timeout: float = 10.0
    ) -> TouchResult:
        """
        Type text into element via CDP

        Args:
            selector: Playwright selector for input field
            text: Text to type
            humanize: Add human-like typing speed
            timeout: Action timeout
        """
        start_time = time.time()

        try:
            element = self.page.locator(selector).first

            # Click to focus
            await element.click(timeout=timeout * 1000)
            await asyncio.sleep(0.2)

            if humanize:
                # Type character by character with random delays
                for char in text:
                    await self.page.keyboard.type(char)
                    await asyncio.sleep(random.uniform(0.05, 0.15))
            else:
                # Fast typing
                await element.fill(text, timeout=timeout * 1000)

            duration = time.time() - start_time
            logger.debug(f"CDP type succeeded: {len(text)} chars ({duration:.2f}s)")

            return TouchResult(
                success=True,
                method_used=TouchMethod.CDP,
                duration=duration
            )

        except Exception as e:
            duration = time.time() - start_time
            logger.warning(f"CDP type failed: {e}")

            return TouchResult(
                success=False,
                method_used=TouchMethod.CDP,
                duration=duration,
                error=str(e)
            )


class ADBTouchExecutor:
    """Execute touch actions via ADB UI Automator + input tap"""

    def __init__(self, device_id: str):
        self.device_id = device_id

    def click(
        self,
        selectors: List[Dict[str, str]],
        fallback_coords: Optional[Tuple[float, float]] = None,
        humanize: bool = True
    ) -> TouchResult:
        """
        Click element via ADB UI Automator

        Args:
            selectors: List of selector dicts, tried in order
                      Example: [{"resource-id": "login_button"}, {"text": "로그인"}]
            fallback_coords: Screen ratio coordinates (0.0-1.0, 0.0-1.0) if selectors fail
            humanize: Add human-like delays
        """
        start_time = time.time()

        # Try each selector in order
        for i, selector in enumerate(selectors):
            try:
                coords = self._find_element_coords(selector)
                if coords:
                    logger.debug(f"ADB found element with selector #{i+1}: {selector}")

                    if humanize:
                        time.sleep(random.uniform(0.1, 0.3))

                    self._tap_coords(coords)
                    duration = time.time() - start_time

                    return TouchResult(
                        success=True,
                        method_used=TouchMethod.ADB_UI_AUTOMATOR,
                        duration=duration
                    )

            except Exception as e:
                logger.debug(f"Selector #{i+1} failed: {e}")
                continue

        # All selectors failed, try fallback coordinates
        if fallback_coords:
            logger.warning(f"Device {self.device_id}: All ADB selectors failed, using coordinates")

            absolute_coords = self._ratio_to_absolute(fallback_coords)
            self._tap_coords(absolute_coords)
            duration = time.time() - start_time

            return TouchResult(
                success=True,
                method_used=TouchMethod.COORDINATES,
                duration=duration,
                fallback_triggered=True
            )

        # Complete failure
        duration = time.time() - start_time
        return TouchResult(
            success=False,
            method_used=TouchMethod.ADB_UI_AUTOMATOR,
            duration=duration,
            error="All selectors failed and no fallback coordinates provided"
        )

    def _find_element_coords(self, selector: Dict[str, str]) -> Optional[Tuple[int, int]]:
        """
        Find element using UI Automator and return center coordinates

        Args:
            selector: Dict with keys like "resource-id", "text", "content-desc"

        Returns:
            (x, y) absolute pixel coordinates, or None if not found
        """
        # Dump UI hierarchy
        dump_cmd = f'adb -s {self.device_id} shell uiautomator dump /dev/stdout'
        result = subprocess.run(dump_cmd, shell=True, capture_output=True, text=True)

        if result.returncode != 0:
            logger.error(f"Device {self.device_id}: UI dump failed")
            return None

        xml_content = result.stdout

        # Parse XML to find element with matching selector
        # (Simplified - in production, use xml.etree.ElementTree)
        for attr, value in selector.items():
            search_str = f'{attr}="{value}"'
            if search_str in xml_content:
                # Extract bounds attribute: bounds="[x1,y1][x2,y2]"
                start_idx = xml_content.find(search_str)
                bounds_idx = xml_content.find('bounds="', start_idx)
                if bounds_idx != -1:
                    bounds_str = xml_content[bounds_idx+8:bounds_idx+30]  # Extract bounds value
                    # Parse: [x1,y1][x2,y2]
                    try:
                        coords = bounds_str.split('][')
                        x1y1 = coords[0].strip('[]').split(',')
                        x2y2 = coords[1].split('"')[0].strip('[]').split(',')

                        x1, y1 = int(x1y1[0]), int(x1y1[1])
                        x2, y2 = int(x2y2[0]), int(x2y2[1])

                        # Return center point
                        center_x = (x1 + x2) // 2
                        center_y = (y1 + y2) // 2

                        return (center_x, center_y)
                    except Exception as e:
                        logger.debug(f"Failed to parse bounds: {e}")

        return None

    def _tap_coords(self, coords: Tuple[int, int]):
        """Execute tap at absolute pixel coordinates"""
        x, y = coords
        cmd = f'adb -s {self.device_id} shell input tap {x} {y}'
        subprocess.run(cmd, shell=True, capture_output=True)
        logger.debug(f"Device {self.device_id}: Tapped at ({x}, {y})")

    def _ratio_to_absolute(self, ratio_coords: Tuple[float, float]) -> Tuple[int, int]:
        """Convert screen ratio coordinates to absolute pixels"""
        # Get screen size
        size_cmd = f'adb -s {self.device_id} shell wm size'
        result = subprocess.run(size_cmd, shell=True, capture_output=True, text=True)

        # Parse: Physical size: 1080x1920
        if 'Physical size:' in result.stdout:
            size_str = result.stdout.split('Physical size:')[1].strip()
            width, height = map(int, size_str.split('x'))
        else:
            # Default fallback
            width, height = 1080, 1920

        ratio_x, ratio_y = ratio_coords
        abs_x = int(width * ratio_x)
        abs_y = int(height * ratio_y)

        return (abs_x, abs_y)


class HybridTouchController:
    """
    Main Hybrid Touch Controller

    Intelligently routes touch actions to appropriate executor based on context
    Implements fallback chain: CDP → ADB UI Automator → Coordinates
    """

    def __init__(self, device_id: str, page: Page):
        self.device_id = device_id
        self.page = page

        self.context_detector = ElementLocationDetector(device_id)
        self.cdp_executor = PlaywrightTouchExecutor(page)
        self.adb_executor = ADBTouchExecutor(device_id)

        self.stats = {
            "cdp_clicks": 0,
            "adb_clicks": 0,
            "coordinate_clicks": 0,
            "fallbacks_triggered": 0
        }

    async def click(
        self,
        element_identifier: Union[str, Dict],
        adb_selectors: Optional[List[Dict[str, str]]] = None,
        fallback_coordinates: Optional[Tuple[float, float]] = None,
        humanize: bool = True,
        force_method: Optional[TouchMethod] = None
    ) -> TouchResult:
        """
        Intelligent click with automatic routing

        Args:
            element_identifier:
                - If str: Playwright selector (for CDP)
                - If dict: ADB selector dict
            adb_selectors: List of ADB selector dicts (fallback chain)
            fallback_coordinates: Screen ratio coords (last resort)
            humanize: Add human-like behavior
            force_method: Force specific method (bypass routing)

        Returns:
            TouchResult with details of execution
        """
        logger.info(f"Device {self.device_id}: Clicking {element_identifier}")

        # Handle forced method (testing/debugging)
        if force_method == TouchMethod.CDP:
            if isinstance(element_identifier, str):
                return await self.cdp_executor.click(element_identifier, humanize)
            else:
                raise ValueError("CDP method requires string selector")

        if force_method == TouchMethod.ADB_UI_AUTOMATOR:
            selectors = adb_selectors or ([element_identifier] if isinstance(element_identifier, dict) else [])
            return self.adb_executor.click(selectors, fallback_coordinates, humanize)

        # Automatic routing based on context
        if isinstance(element_identifier, str):
            context = self.context_detector.detect_context(element_identifier)
        else:
            context = ElementContext.NATIVE_UI

        # Route 1: Try CDP if WebView element
        if context == ElementContext.WEBVIEW and isinstance(element_identifier, str):
            result = await self.cdp_executor.click(element_identifier, humanize)

            if result.success:
                self.stats["cdp_clicks"] += 1
                return result

            logger.warning(f"Device {self.device_id}: CDP failed, falling back to ADB")
            self.stats["fallbacks_triggered"] += 1

        # Route 2: Try ADB UI Automator
        if adb_selectors:
            result = self.adb_executor.click(adb_selectors, fallback_coordinates, humanize)

            if result.success:
                if result.method_used == TouchMethod.ADB_UI_AUTOMATOR:
                    self.stats["adb_clicks"] += 1
                else:
                    self.stats["coordinate_clicks"] += 1
                return result

        # Route 3: Last resort - coordinates only
        if fallback_coordinates:
            logger.warning(f"Device {self.device_id}: All methods failed, using coordinates")
            self.stats["coordinate_clicks"] += 1
            self.stats["fallbacks_triggered"] += 1

            abs_coords = self.adb_executor._ratio_to_absolute(fallback_coordinates)
            self.adb_executor._tap_coords(abs_coords)

            return TouchResult(
                success=True,
                method_used=TouchMethod.COORDINATES,
                duration=0.5,
                fallback_triggered=True
            )

        # Complete failure
        return TouchResult(
            success=False,
            method_used=TouchMethod.CDP,  # Last attempted
            duration=0.0,
            error="All methods exhausted, no coordinates provided"
        )

    async def type_text(
        self,
        element_identifier: str,
        text: str,
        humanize: bool = True
    ) -> TouchResult:
        """
        Type text with automatic routing (CDP preferred for web forms)

        Args:
            element_identifier: Playwright selector for input field
            text: Text to type
            humanize: Human-like typing speed
        """
        logger.info(f"Device {self.device_id}: Typing {len(text)} chars into {element_identifier}")

        # Try CDP first (web forms)
        result = await self.cdp_executor.type_text(element_identifier, text, humanize)

        if result.success:
            return result

        # Fallback to ADB input (if CDP fails)
        logger.warning(f"Device {self.device_id}: CDP type failed, falling back to ADB")
        # TODO: Implement ADB text input via clipboard method
        # For now, return CDP failure
        return result

    def get_stats(self) -> Dict:
        """Get touch execution statistics"""
        total = sum([
            self.stats["cdp_clicks"],
            self.stats["adb_clicks"],
            self.stats["coordinate_clicks"]
        ])

        return {
            **self.stats,
            "total_clicks": total,
            "cdp_percentage": (self.stats["cdp_clicks"] / total * 100) if total > 0 else 0,
            "adb_percentage": (self.stats["adb_clicks"] / total * 100) if total > 0 else 0,
            "coordinate_percentage": (self.stats["coordinate_clicks"] / total * 100) if total > 0 else 0,
            "fallback_rate": (self.stats["fallbacks_triggered"] / total * 100) if total > 0 else 0
        }