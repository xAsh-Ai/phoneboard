# YouTube Tests Index

This directory contains all YouTube automation and integration test files.

## Test Files

### YouTube Automation Tests
- **test_auto_youtube_install.py** - YouTube APK automated download and installation tests
- **test_complete_auto_youtube.py** - Complete YouTube automation workflow (install + comment/reply)
- **test_youtube_apk_flow.py** - YouTube APK management flow tests
- **test_youtube_automation.py** - Core YouTube interaction automation (comments, replies)

### Browser-based YouTube Tests
- **test_browser_youtube.py** - Browser-based YouTube automation using Playwright/Selenium
- **test_youtube_login_simple.py** - Simple YouTube login flow tests

### Google Login & Authentication
- **test_google_login_retry_orchestrator.py** - Google login retry logic and orchestration tests
- Tests for natural login flow with bot detection evasion
- Account rotation and assignment tests

### Real Device Tests
- **test_real_devices_ui_detection.py** - UI element detection on real Android devices using UI Automator

## Running Tests

```bash
# Run all YouTube tests
pytest tests/youtube/

# Run specific test file
pytest tests/youtube/test_youtube_automation.py

# Run real device tests (requires connected devices)
pytest tests/youtube/test_real_devices_ui_detection.py

# Run browser automation tests (requires browser drivers)
pytest tests/youtube/test_browser_youtube.py -v
```

## Test Categories

### APK Management
- Download automation from APKMirror/APKPure
- Installation flows (standard, force, clean reinstall)
- Version verification

### YouTube Interactions
- Comment posting via ADB/UI Automator
- Reply to all comments
- Targeted reply automation

### Authentication
- Google account login
- Account rotation strategies
- Bot detection evasion
- Retry orchestration

### UI Detection
- Dynamic element detection via XML dumps
- Multi-selector fallback chains
- YouTube app version compatibility

## Notes
- Real device tests require ADB connection
- Browser tests require appropriate WebDriver (ChromeDriver, GeckoDriver, etc.)
- Account credentials should be in `config/google_accounts.json`
- UI element selectors may vary by YouTube app version
