"""
Quick Start Example: Hybrid Google Login

This example demonstrates how to use the hybrid Google login system
for a single device with minimal setup.

Usage:
    python examples/hybrid_login_quickstart.py

Expected:
    Login completes in 20-30 seconds without CAPTCHA challenge

Author: PhoneBoard Development Team
Created: 2025-01-06
"""

import asyncio
import sys
import time
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.youtube.google_login_hybrid import GoogleLoginHybrid, LoginResult
from src.youtube.cdp_chrome_manager import CDPChromeManager


# ============================================================================
# Configuration
# ============================================================================

DEVICE_ID = "988919484344525849"  # Samsung SM-G9550
DEVICE_INDEX = 0
EMAIL = "hathithanhnhan475@gmail.com"
PASSWORD = "hv34QSj1miXt11F"  # From config/google_accounts.json
ADB_PATH = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"


# ============================================================================
# Main Quick Start Function
# ============================================================================

async def hybrid_login_quickstart():
    """
    Quick start demonstration of hybrid Google login.
    
    This script:
    1. Initializes CDP connection
    2. Uses hybrid approach (CDP detection + ADB interaction)
    3. Attempts to log into Google account
    4. Reports success/failure
    """
    print("=" * 70)
    print("HYBRID GOOGLE LOGIN - QUICK START")
    print("=" * 70)
    print(f"Device: {DEVICE_ID}")
    print(f"Email: {EMAIL}")
    print()
    
    cdp_manager = None
    hybrid_login = None
    
    try:
        # Step 1: Initialize Playwright
        print("Step 1: Initializing Playwright...")
        cdp_manager = CDPChromeManager()
        await cdp_manager.initialize_playwright()
        print("  [OK] Playwright initialized")
        print()
        
        # Step 2: Setup device with CDP
        print(f"Step 2: Setting up CDP connection to device {DEVICE_ID}...")
        connection_info = await cdp_manager.setup_device(DEVICE_ID, DEVICE_INDEX, stealth=True)
        print(f"  [OK] CDP connected: {connection_info.cdp_url}")
        print(f"  [OK] Stealth mode enabled")
        print()
        
        # Step 3: Get page and create hybrid login instance
        print("Step 3: Creating hybrid login system...")
        page = await cdp_manager.get_page(DEVICE_ID)
        hybrid_login = GoogleLoginHybrid(
            page=page,
            device_id=DEVICE_ID,
            adb_path=ADB_PATH
        )
        print("  [OK] Hybrid system ready (CDP detection + ADB interaction)")
        print()
        
        # Step 4: Execute login
        print("Step 4: Executing login flow...")
        print(f"  - Navigating to Google login page...")
        print(f"  - Entering email via ADB...")
        print(f"  - Clicking Next via ADB...")
        print(f"  - Entering password via ADB...")
        print(f"  - Verifying login success via CDP...")
        print()
        
        start_time = time.time()
        result = await hybrid_login.login(email=EMAIL, password=PASSWORD)
        duration = time.time() - start_time
        
        # Step 5: Report results
        print("=" * 70)
        print("RESULTS")
        print("=" * 70)

        if result.is_success():
            print(f"[SUCCESS] Login completed!")
            print(f"Duration: {duration:.2f}s")
            print(f"Retries: {result.retries_used}")
            print()
            print("What happened:")
            print("  1. CDP detected element positions")
            print("  2. ADB tapped and typed (undetectable)")
            print("  3. Google saw legitimate touch events")
            print("  4. Login completed without CAPTCHA")
            print()
            print("You can now:")
            print("  - Navigate YouTube")
            print("  - Post comments")
            print("  - Use authenticated features")
            return True
        else:
            print(f"[FAILED] Login did not complete")
            print(f"Reason: {result.result.value}")
            print(f"Duration: {duration:.2f}s")
            print(f"Retries: {result.retries_used}")
            if result.error_message:
                print(f"Error: {result.error_message}")
            print()
            print("Possible causes:")
            from src.youtube.google_login_hybrid import LoginResult
            if result.result == LoginResult.CAPTCHA_DETECTED:
                print("  - CAPTCHA challenge appeared")
                print("  - Try again (success rate: 70-90%)")
            elif result.result == LoginResult.TIMEOUT:
                print("  - Network or page loading timeout")
                print("  - Check internet connection")
            elif result.result == LoginResult.ELEMENT_NOT_FOUND:
                print("  - UI element detection failed")
                print("  - Google may have changed UI")
            else:
                print(f"  - See reason: {result.result.value}")
            return False
            
    except Exception as e:
        print(f"\n[EXCEPTION] {e}")
        print(f"Type: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # Step 8: Cleanup
        print()
        print("Step 8: Cleaning up...")
        if cdp_manager:
            await cdp_manager.cleanup_all()
            print("  [OK] CDP connections closed")
        print()
        print("=" * 70)


# ============================================================================
# Run Quick Start
# ============================================================================

if __name__ == "__main__":
    print()
    success = asyncio.run(hybrid_login_quickstart())

    if success:
        print("=" * 70)
        print("QUICK START COMPLETE - SUCCESS!")
        print("=" * 70)
        print()
        print("You can now:")
        print("  1. Integrate with YouTube automation")
        print("  2. Scale to all 16 devices")
        print("  3. Add account rotation logic")
        print()
        print("Next: Run success rate test")
        print("  pytest tests/youtube/test_google_login_hybrid.py -v -s")
        print()
        sys.exit(0)
    else:
        print("=" * 70)
        print("QUICK START FAILED - SEE TROUBLESHOOTING ABOVE")
        print("=" * 70)
        sys.exit(1)
