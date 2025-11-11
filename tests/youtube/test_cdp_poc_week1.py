"""
CDP PoC Test - Week 1: Basic CDP Connection & Navigation

Test Objectives:
1. ✅ Discover Chrome CDP socket
2. ✅ Establish ADB port forwarding
3. ✅ Connect Playwright to Chrome via CDP
4. ✅ Navigate to www.google.com
5. ✅ Detect "로그인" button via CDP selector
6. ✅ Verify no "unsafe browser" bot detection message

Success Criteria:
- CDP connection stable for 5 minutes
- Navigate to Google without bot detection
- Element detection via Playwright selectors works
- No session drops during 10 consecutive operations

Test Device: 988919484344525849 (Samsung SM-G9550)

Author: PhoneBoard Development Team
Created: 2025-01-06
"""

import pytest
import pytest_asyncio
import asyncio
import logging
from datetime import datetime, timedelta

# Import CDP modules
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.youtube.cdp_chrome_manager import (
    CDPChromeManager,
    CDPSessionMonitor,
    SocketNotFoundError,
    CDPConnectionError
)


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Test device
TEST_DEVICE_ID = "988919484344525849"  # Samsung SM-G9550
DEVICE_INDEX = 0  # First device, port 9222


@pytest_asyncio.fixture
async def cdp_manager():
    """Fixture: CDP Chrome Manager"""
    manager = CDPChromeManager()
    await manager.initialize_playwright()
    yield manager
    await manager.cleanup_all()


@pytest.mark.asyncio
async def test_1_chrome_installed(cdp_manager):
    """
    Test 1: Verify Chrome is installed on device

    Prerequisites:
    - Chrome APK installed (com.android.chrome)
    - Chrome version: 120.x or later
    """
    logger.info("=" * 60)
    logger.info("TEST 1: Verify Chrome Installation")
    logger.info("=" * 60)

    import subprocess

    # Check if Chrome is installed
    cmd = f'adb -s {TEST_DEVICE_ID} shell pm list packages | grep com.android.chrome'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

    assert 'com.android.chrome' in result.stdout, \
        "Chrome not installed. Install Chrome APK first: adb install apks/chrome.apk"

    logger.info("✅ Chrome is installed")

    # Get Chrome version
    version_cmd = f'adb -s {TEST_DEVICE_ID} shell dumpsys package com.android.chrome | grep versionName'
    version_result = subprocess.run(version_cmd, shell=True, capture_output=True, text=True)

    logger.info(f"Chrome version: {version_result.stdout.strip()}")


@pytest.mark.asyncio
async def test_2_socket_discovery(cdp_manager):
    """
    Test 2: CDP Socket Discovery

    Tests:
    - Discover chrome_devtools_remote_<PID> socket
    - Verify socket exists in /proc/net/unix
    - Handle multiple sockets (if present)
    """
    logger.info("=" * 60)
    logger.info("TEST 2: CDP Socket Discovery")
    logger.info("=" * 60)

    # Ensure Chrome is running
    import subprocess
    subprocess.run(
        f'adb -s {TEST_DEVICE_ID} shell am start -n com.android.chrome/com.google.android.apps.chrome.Main',
        shell=True,
        capture_output=True
    )
    await asyncio.sleep(3)  # Wait for Chrome to start

    # Discover socket
    socket_name = cdp_manager.socket_discovery.discover_socket(TEST_DEVICE_ID)

    assert socket_name.startswith('chrome_devtools_remote'), \
        f"Invalid socket name: {socket_name}"

    logger.info(f"✅ Socket discovered: {socket_name}")

    # Extract PID (if present)
    if '_' in socket_name and socket_name.split('_')[-1].isdigit():
        chrome_pid = int(socket_name.split('_')[-1])
        logger.info(f"Chrome PID: {chrome_pid}")
    else:
        logger.info("Socket name does not contain PID (generic socket)")

    # Verify socket exists
    verify_cmd = f'adb -s {TEST_DEVICE_ID} shell "grep -a {socket_name} /proc/net/unix"'
    verify_result = subprocess.run(verify_cmd, shell=True, capture_output=True, text=True)

    assert socket_name in verify_result.stdout, \
        f"Socket {socket_name} not found in /proc/net/unix"

    logger.info("✅ Socket verified in /proc/net/unix")


@pytest.mark.asyncio
async def test_3_port_forwarding(cdp_manager):
    """
    Test 3: ADB Port Forwarding

    Tests:
    - Set up port forwarding: tcp:9222 → localabstract:chrome_devtools_remote_<PID>
    - Verify forwarding is active
    - Test HTTP request to localhost:9222
    """
    logger.info("=" * 60)
    logger.info("TEST 3: ADB Port Forwarding")
    logger.info("=" * 60)

    # Discover socket
    socket_name = cdp_manager.socket_discovery.discover_socket(TEST_DEVICE_ID)
    local_port = 9222

    # Set up forwarding
    success = cdp_manager.port_manager.setup_forwarding(
        TEST_DEVICE_ID,
        local_port,
        socket_name
    )

    assert success, "Port forwarding setup failed"
    logger.info(f"✅ Port forwarding established: {local_port} → {socket_name}")

    # Verify forwarding
    is_active = cdp_manager.port_manager.verify_forwarding(TEST_DEVICE_ID, local_port)
    assert is_active, "Port forwarding verification failed"

    logger.info("✅ Port forwarding verified")

    # Test HTTP request to CDP endpoint
    import requests
    try:
        response = requests.get(f"http://localhost:{local_port}/json/version", timeout=5)
        assert response.status_code == 200, f"CDP endpoint returned {response.status_code}"

        version_info = response.json()
        logger.info(f"CDP endpoint responded: {version_info.get('Browser', 'Unknown')}")
        logger.info(f"Protocol version: {version_info.get('Protocol-Version', 'Unknown')}")

        logger.info("✅ CDP endpoint is accessible")

    except Exception as e:
        pytest.fail(f"CDP endpoint not accessible: {e}")


@pytest.mark.asyncio
async def test_4_playwright_connection(cdp_manager):
    """
    Test 4: Playwright CDP Connection

    Tests:
    - Connect Playwright to Chrome via CDP URL
    - Get browser contexts and pages
    - Verify connection is stable
    """
    logger.info("=" * 60)
    logger.info("TEST 4: Playwright CDP Connection")
    logger.info("=" * 60)

    # Complete device setup
    connection_info = await cdp_manager.setup_device(TEST_DEVICE_ID, DEVICE_INDEX)

    assert connection_info.browser is not None, "Browser connection is None"
    logger.info(f"✅ Playwright connected to {connection_info.cdp_url}")

    # Get or create a stable page
    page = await cdp_manager.get_page(TEST_DEVICE_ID)
    assert page is not None, "Failed to get page"
    logger.info("✅ Playwright page obtained")

    # Navigate to a stable page to verify connection works
    # Use about:blank to avoid any network/loading issues
    try:
        await page.goto("about:blank", wait_until="domcontentloaded", timeout=10000)
        logger.info("✅ Successfully navigated to about:blank")
        
        # Verify we can interact with the page
        title = await page.title()
        logger.info(f"Page title: '{title}'")
        logger.info("✅ Playwright connection fully working")
        
    except Exception as e:
        logger.error(f"Failed to navigate or get title: {e}")
        raise


@pytest.mark.asyncio
async def test_5_navigate_to_google(cdp_manager):
    """
    Test 5: Navigate to www.google.com

    Tests:
    - Navigate via CDP (page.goto)
    - Verify no "unsafe browser" message (bot detection)
    - Verify page title contains "Google"
    - Check page load time
    """
    logger.info("=" * 60)
    logger.info("TEST 5: Navigate to Google")
    logger.info("=" * 60)

    # Setup device
    await cdp_manager.setup_device(TEST_DEVICE_ID, DEVICE_INDEX)
    page = await cdp_manager.get_page(TEST_DEVICE_ID)

    # Navigate to Google
    start_time = datetime.now()
    logger.info("Navigating to https://www.google.com ...")

    response = await page.goto("https://www.google.com", wait_until="domcontentloaded")
    load_time = (datetime.now() - start_time).total_seconds()

    logger.info(f"Page loaded in {load_time:.2f} seconds")
    logger.info(f"HTTP status: {response.status}")

    assert response.status == 200, f"Unexpected HTTP status: {response.status}"

    # Get page title
    title = await page.title()
    logger.info(f"Page title: {title}")

    assert "Google" in title, f"Unexpected page title: {title}"
    logger.info("✅ Navigated to Google successfully")

    # Critical: Check for bot detection message
    page_content = await page.content()

    bot_detection_keywords = [
        "unsafe browser",  # English
        "브라우저 또는 앱이 안전하지 않을 수 있습니다",  # Korean
        "unusual traffic",
        "automated requests"
    ]

    for keyword in bot_detection_keywords:
        if keyword.lower() in page_content.lower():
            pytest.fail(f"❌ BOT DETECTION TRIGGERED: Found '{keyword}' in page content")

    logger.info("✅ NO BOT DETECTION - Page appears normal")


@pytest.mark.asyncio
async def test_6_detect_login_button(cdp_manager):
    """
    Test 6: Detect "로그인" Button via CDP

    Tests:
    - Find login button using Playwright selector
    - Verify element is visible
    - Get element bounding box
    - Test multiple selector variants
    """
    logger.info("=" * 60)
    logger.info("TEST 6: Detect Login Button")
    logger.info("=" * 60)

    # Setup and navigate
    await cdp_manager.setup_device(TEST_DEVICE_ID, DEVICE_INDEX)
    page = await cdp_manager.get_page(TEST_DEVICE_ID)
    await page.goto("https://www.google.com", wait_until="domcontentloaded")

    # Wait for page to settle
    await asyncio.sleep(2)

    # Try multiple selectors (fallback chain)
    selectors = [
        "text=로그인",  # Korean "Login"
        "text=Sign in",  # English
        "a:has-text('로그인')",
        "a:has-text('Sign in')",
        "[aria-label*='Sign in']",
        "[aria-label*='로그인']"
    ]

    login_button = None
    used_selector = None

    for selector in selectors:
        try:
            element = page.locator(selector).first
            await element.wait_for(state="visible", timeout=3000)
            login_button = element
            used_selector = selector
            logger.info(f"✅ Login button found with selector: {selector}")
            break
        except Exception as e:
            logger.debug(f"Selector '{selector}' failed: {e}")
            continue

    assert login_button is not None, \
        f"Login button not found. Tried selectors: {selectors}"

    # Get bounding box
    box = await login_button.bounding_box()
    if box:
        logger.info(f"Login button position: x={box['x']}, y={box['y']}, "
                   f"width={box['width']}, height={box['height']}")
    else:
        logger.warning("Could not get bounding box (element may be off-screen)")

    # Get element text
    text = await login_button.inner_text()
    logger.info(f"Button text: '{text}'")

    logger.info(f"✅ Login button detection complete")


@pytest.mark.asyncio
async def test_7_session_stability_5min(cdp_manager):
    """
    Test 7: CDP Session Stability (5 minutes)

    Tests:
    - Maintain CDP connection for 5 minutes
    - Execute health checks every 30 seconds
    - Detect any session drops
    - Verify consistent page.evaluate() responses

    Success Criteria: No session drops in 5 minutes
    """
    logger.info("=" * 60)
    logger.info("TEST 7: Session Stability (5 minutes)")
    logger.info("=" * 60)

    # Setup
    await cdp_manager.setup_device(TEST_DEVICE_ID, DEVICE_INDEX)
    page = await cdp_manager.get_page(TEST_DEVICE_ID)
    await page.goto("https://www.google.com")

    # Create session monitor
    monitor = CDPSessionMonitor(TEST_DEVICE_ID)

    # Run health checks for 5 minutes
    duration = 5 * 60  # 5 minutes in seconds
    check_interval = 30  # Check every 30 seconds
    checks_count = duration // check_interval

    logger.info(f"Starting {checks_count} health checks over {duration} seconds...")

    start_time = datetime.now()
    check_num = 0
    failures = []

    while (datetime.now() - start_time).total_seconds() < duration:
        check_num += 1
        elapsed = (datetime.now() - start_time).total_seconds()

        logger.info(f"Health check #{check_num} (elapsed: {elapsed:.0f}s)")

        # Health check
        is_alive = await monitor.is_session_alive(page)

        if not is_alive:
            failures.append({
                "check_num": check_num,
                "elapsed": elapsed,
                "timestamp": datetime.now()
            })
            logger.error(f"❌ Session health check FAILED at {elapsed:.0f}s")
        else:
            logger.info(f"✅ Session alive (last action: {monitor.last_successful_action})")

        # Wait for next check
        await asyncio.sleep(check_interval)

    # Summary
    logger.info("=" * 60)
    logger.info(f"Stability test complete:")
    logger.info(f"  Duration: {duration} seconds")
    logger.info(f"  Health checks: {check_num}")
    logger.info(f"  Failures: {len(failures)}")

    if failures:
        logger.error("❌ SESSION DROPS DETECTED:")
        for failure in failures:
            logger.error(f"  - Check #{failure['check_num']} at {failure['elapsed']:.0f}s")

        pytest.fail(f"CDP session unstable: {len(failures)} drops in {duration}s")
    else:
        logger.info("✅ CDP SESSION STABLE for 5 minutes")


@pytest.mark.asyncio
async def test_8_consecutive_operations(cdp_manager):
    """
    Test 8: 10 Consecutive CDP Operations

    Tests:
    - Navigate to Google 10 times
    - Detect login button each time
    - No session drops
    - Measure average operation time

    Success Criteria: 10/10 successful operations, no session drops
    """
    logger.info("=" * 60)
    logger.info("TEST 8: 10 Consecutive Operations")
    logger.info("=" * 60)

    # Setup
    await cdp_manager.setup_device(TEST_DEVICE_ID, DEVICE_INDEX)
    page = await cdp_manager.get_page(TEST_DEVICE_ID)
    monitor = CDPSessionMonitor(TEST_DEVICE_ID)

    results = []

    for i in range(1, 11):
        logger.info(f"\nOperation #{i}/10")
        start_time = datetime.now()

        try:
            # Navigate
            await page.goto("https://www.google.com", wait_until="domcontentloaded")

            # Detect login button
            login_button = page.locator("text=로그인").first
            await login_button.wait_for(state="visible", timeout=5000)

            # Health check
            is_alive = await monitor.is_session_alive(page)

            duration = (datetime.now() - start_time).total_seconds()

            results.append({
                "operation": i,
                "success": is_alive,
                "duration": duration
            })

            status = "✅" if is_alive else "❌"
            logger.info(f"{status} Operation #{i} completed in {duration:.2f}s")

        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            results.append({
                "operation": i,
                "success": False,
                "duration": duration,
                "error": str(e)
            })
            logger.error(f"❌ Operation #{i} FAILED: {e}")

        await asyncio.sleep(1)  # Brief pause between operations

    # Summary
    logger.info("=" * 60)
    successful = sum(1 for r in results if r["success"])
    avg_time = sum(r["duration"] for r in results) / len(results)

    logger.info(f"Consecutive operations test complete:")
    logger.info(f"  Total: 10")
    logger.info(f"  Successful: {successful}")
    logger.info(f"  Failed: {10 - successful}")
    logger.info(f"  Success rate: {successful / 10 * 100:.1f}%")
    logger.info(f"  Avg operation time: {avg_time:.2f}s")

    assert successful == 10, \
        f"❌ Only {successful}/10 operations succeeded. CDP session unstable."

    logger.info("✅ ALL 10 CONSECUTIVE OPERATIONS SUCCEEDED")


# Run all tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])