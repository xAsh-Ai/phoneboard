# Hybrid CDP+ADB Quick Start Guide

**For Developers**: Fast reference for implementing hybrid Google login

---

## 1-Minute Overview

**Problem**: CDP is detected by Google bot protection
**Solution**: Use CDP to find elements, ADB to interact (undetectable)

```
CDP (Detection)  →  Find element coordinates
                 →  Translate to screen pixels
ADB (Interaction) →  Tap coordinates
                 →  Type text
CDP (Verification) → Confirm action succeeded
```

---

## 5-Minute Implementation

### Step 1: Initialize Layers

```python
from src.youtube.cdp_chrome_manager import CDPChromeManager
from src.youtube.hybrid_google_login.layers.cdp_detection import CDPDetectionLayer
from src.youtube.hybrid_google_login.layers.adb_interaction import ADBInteractionLayer
from src.youtube.hybrid_google_login.layers.coordination import HybridCoordinator

# Setup CDP connection
cdp_manager = CDPChromeManager()
await cdp_manager.initialize_playwright()
await cdp_manager.setup_device(device_id, device_index=0)
page = await cdp_manager.get_page(device_id)

# Initialize layers
cdp_layer = CDPDetectionLayer(page, device_id)
adb_layer = ADBInteractionLayer(device_id, adb_path=ADB_PATH)
coordinator = HybridCoordinator(cdp_layer, adb_layer, device_id)
```

### Step 2: Click Element (Hybrid)

```python
# CDP finds element, ADB taps coordinates
success = await coordinator.click_element(
    selector='button:has-text("Next")',
    verify_selector='input[type="password"]',  # Verify next page appears
    max_retries=3
)
```

### Step 3: Type Text (Hybrid)

```python
# CDP finds input field, ADB types text
success = await coordinator.type_into_element(
    selector='input[type="email"]',
    text="test@gmail.com",
    verify=True,  # Verify input value matches
    method="slow"  # Human-like char-by-char (80-150ms per char)
)
```

### Step 4: Complete Login

```python
from src.youtube.hybrid_google_login.google_login_flow import perform_google_login

result = await perform_google_login(
    device_id="988919484344525849",
    email="test@gmail.com",
    password="test_password_123",
    cdp_manager=cdp_manager
)

if result.is_success():
    print("Login SUCCESS")
elif result.is_fatal():
    print("CAPTCHA detected - abort")
else:
    print("Login failed - can retry")
```

---

## Common Patterns

### Pattern 1: Wait and Click

```python
# Wait for element, then click it
success = await coordinator.wait_and_click(
    selector='button:has-text("Next")',
    timeout=10.0
)
```

### Pattern 2: Click with Verification

```python
# Click and verify state changed
success = await coordinator.click_element(
    selector='button#submit',
    verify_selector='div.success-message'  # Should appear after click
)
```

### Pattern 3: Type with Auto-Method Selection

```python
# Auto-selects typing method based on text characteristics
success = await coordinator.type_into_element(
    selector='input[name="username"]',
    text="user@example.com",
    method="auto"  # "slow" for short ASCII, "clipboard" for long/Unicode
)
```

### Pattern 4: Retry with Exponential Backoff

```python
from src.youtube.hybrid_google_login.verification.retry_strategy import RetryStrategy

retry_strategy = RetryStrategy(max_retries=3, base_delay=1.0)

async def action():
    return await coordinator.click_element(...)

result = await retry_strategy.execute_with_retry(
    action,
    "Click Next button",
    device_id
)
```

---

## Coordinate Translation

### How It Works

```python
# CDP gives viewport coordinates
bounds = await cdp_layer.find_element_bounds('button')
# bounds = BoundingBox(x=100, y=200, width=300, height=50)

# Update viewport info (scroll position, zoom)
await coordinator.translator.update_viewport_info(page)

# Translate to ADB coordinates
adb_coords = coordinator.translator.viewport_to_adb(bounds)
# adb_coords = ADBCoordinates(x=250, y=225)  # Center of element

# Tap coordinates
adb_layer.tap_absolute(adb_coords.x, adb_coords.y, humanize=True)
```

### When to Update Viewport Info

**ALWAYS** update before translating coordinates:
- After page navigation
- After scrolling
- After page load
- Before each action

```python
# Best practice: Update before each action
await coordinator.translator.update_viewport_info(page)
success = await coordinator.click_element(...)
```

---

## Text Input Methods

### Method Comparison

| Method | Speed | Detection Risk | Unicode | Use Case |
|--------|-------|----------------|---------|----------|
| `"slow"` | Slow (80-150ms/char) | Very Low | Partial | Passwords, emails |
| `"clipboard"` | Fast (300ms total) | Medium | Yes | Long text, Unicode |
| `"auto"` | Variable | Low | Yes | General purpose |

### When to Use Each Method

```python
# Passwords: Use "slow" (most human-like)
await coordinator.type_into_element(
    selector='input[type="password"]',
    text=password,
    method="slow"
)

# Long text: Use "clipboard" (speed)
await coordinator.type_into_element(
    selector='textarea',
    text=long_comment,
    method="clipboard"
)

# General: Use "auto" (smart selection)
await coordinator.type_into_element(
    selector='input',
    text=text,
    method="auto"  # Picks best method
)
```

---

## Error Handling

### Result Types

```python
from src.youtube.hybrid_google_login.models import ActionResult

result = await perform_google_login(...)

if result.result == ActionResult.SUCCESS:
    # Login succeeded
    pass

elif result.result == ActionResult.CAPTCHA_DETECTED:
    # FATAL: Bot detection triggered
    # Abort and switch account
    pass

elif result.result == ActionResult.ELEMENT_NOT_FOUND:
    # Recoverable: Retry with backoff
    pass

elif result.result == ActionResult.TIMEOUT:
    # Recoverable: Retry or increase timeout
    pass
```

### Checking Result Status

```python
if result.is_success():
    # Action succeeded and verified
    pass

if result.is_fatal():
    # Cannot recover, abort
    pass

if result.is_recoverable():
    # Can retry this action
    pass
```

---

## CAPTCHA Detection

### Automatic Detection

```python
# Automatic check in perform_google_login()
# No manual check needed
result = await perform_google_login(...)

if result.is_fatal():
    logger.error("CAPTCHA detected - account flagged")
    # Switch to next account
```

### Manual Check

```python
# Check at any time
has_captcha = await cdp_layer.is_captcha_present()

if has_captcha:
    logger.error("Bot detection triggered")
    # Abort and switch account
```

### What Triggers CAPTCHA

- **Pure CDP interaction** (click/type via Playwright)
- Too fast timing (no delays)
- Perfect center clicks (no randomness)
- No typing delays
- Repeated failed login attempts

### What Avoids CAPTCHA

- **Hybrid approach** (CDP detection + ADB interaction)
- Human-like timing (random delays)
- Random click positions (within element)
- Char-by-char typing with delays
- Occasional typing errors

---

## Timing & Humanization

### Built-in Humanization

All timing is automatically humanized:

```python
# Tap with humanization
adb_layer.tap_absolute(x, y, humanize=True)
# Adds: ±3px jitter, 100-300ms delay

# Type with humanization
adb_layer.type_text_slow(text)
# Adds: 80-150ms per char, thinking pauses, typing errors
```

### Custom Timing

```python
# Custom character delays
adb_layer.type_text_slow(
    text="example",
    char_delay_ms=(100, 200)  # 100-200ms per char (slower)
)

# Manual delays
await asyncio.sleep(random.uniform(0.5, 1.0))  # Human-like pause
```

---

## Debugging Tips

### Enable Debug Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("src.youtube.hybrid_google_login")
logger.setLevel(logging.DEBUG)
```

### Capture Screenshots

```python
# Automatic screenshot on failure
result = await coordinator.click_element(...)

if not result.is_success():
    screenshot_path = f"screenshots/debug/{device_id}_{int(time.time())}.png"
    await page.screenshot(path=screenshot_path)
    logger.error(f"Action failed, screenshot: {screenshot_path}")
```

### Verify Coordinates

```python
# Print translated coordinates
bounds = await cdp_layer.find_element_bounds(selector)
coords = coordinator.translator.viewport_to_adb(bounds)
logger.debug(f"Element bounds: {bounds}")
logger.debug(f"ADB coordinates: {coords}")

# Visual verification: Draw circle at tap location
await page.evaluate(f"""
    () => {{
        const div = document.createElement('div');
        div.style.position = 'fixed';
        div.style.left = '{bounds.x + bounds.width/2}px';
        div.style.top = '{bounds.y + bounds.height/2}px';
        div.style.width = '20px';
        div.style.height = '20px';
        div.style.borderRadius = '50%';
        div.style.backgroundColor = 'red';
        div.style.zIndex = '9999';
        document.body.appendChild(div);
    }}
""")
await page.screenshot(path="debug_coords.png")
```

---

## Integration with Existing Code

### Replace Pure CDP Login

```python
# OLD: Pure CDP (gets detected)
from src.youtube.enhanced_login_system import EnhancedLoginSystem

login_system = EnhancedLoginSystem()
success = await login_system.login(email, password)  # CAPTCHA triggers

# NEW: Hybrid CDP+ADB (undetectable)
from src.youtube.hybrid_google_login.google_login_flow import perform_google_login

result = await perform_google_login(device_id, email, password, cdp_manager)
success = result.is_success()  # No CAPTCHA
```

### Integrate with Retry Orchestrator

```python
from src.youtube.google_login_retry_orchestrator import GoogleLoginRetryOrchestrator

class GoogleLoginRetryOrchestrator:
    async def attempt_login_hybrid(self, device_id, email, password):
        """New hybrid login method"""
        result = await perform_google_login(device_id, email, password, self.cdp_manager)

        if result.is_success():
            return True

        if result.is_fatal():
            # CAPTCHA detected, mark account as bot-flagged
            self.mark_account_flagged(email)
            return False

        # Recoverable failure, can retry
        return False
```

---

## Performance Optimization

### Reduce Login Time

```python
# Use "clipboard" method for long text
await coordinator.type_into_element(
    selector='input[type="email"]',
    text="verylongemailaddress@example.com",
    method="clipboard"  # 300ms vs 2+ seconds
)

# Reduce verification timeout
bounds = await cdp_layer.find_element_bounds(
    selector='button',
    timeout=5.0  # Default is 10.0
)

# Skip optional verifications
success = await coordinator.click_element(
    selector='button',
    verify_selector=None  # Skip verification (faster but less safe)
)
```

### Parallel Execution

```python
import asyncio

# Login 16 devices concurrently
tasks = [
    perform_google_login(device_id, email, password, cdp_manager)
    for device_id, email, password in device_credentials
]

results = await asyncio.gather(*tasks)

# Check results
success_count = sum(1 for r in results if r.is_success())
print(f"{success_count}/16 devices logged in successfully")
```

---

## Common Issues & Solutions

### Issue 1: Element Not Found

**Symptoms**: `ActionResult.ELEMENT_NOT_FOUND`

**Causes**:
- Page not fully loaded
- Element selector changed
- Element hidden/invisible

**Solutions**:
```python
# Wait longer for page load
await asyncio.sleep(2.0)

# Try multiple selectors (fallback chain)
selectors = [
    'button:has-text("Next")',
    'button:has-text("다음")',
    'button[type="submit"]'
]

for selector in selectors:
    bounds = await cdp_layer.find_element_bounds(selector)
    if bounds:
        break

# Check page state
current_url = page.url
logger.debug(f"Current URL: {current_url}")
```

### Issue 2: Element Moved

**Symptoms**: Tap hits wrong location, action fails verification

**Causes**:
- Page scrolled between detection and tap
- Element animated/repositioned
- Viewport changed

**Solutions**:
```python
# Update viewport info immediately before tap
await coordinator.translator.update_viewport_info(page)

# Re-verify element position before tap (built-in)
success = await coordinator.click_element(...)  # Automatically re-checks

# Increase anti-race-condition delay
# In config.py:
ANTI_RACE_CONDITION_DELAY = 0.5  # Increase from 0.2
```

### Issue 3: CAPTCHA Still Triggers

**Symptoms**: `ActionResult.CAPTCHA_DETECTED`

**Causes**:
- Timing still too fast
- Account flagged from previous attempts
- IP address flagged

**Solutions**:
```python
# Increase humanization delays
# In config.py:
TEXT_INPUT_CHAR_DELAY_MIN = 0.15  # Increase from 0.08
TEXT_INPUT_CHAR_DELAY_MAX = 0.25  # Increase from 0.15

# Add more thinking pauses
THINKING_PAUSE_MIN = 0.5  # Increase from 0.3

# Use fresh account
# Switch to account that hasn't been used recently

# Use different IP
# Rotate VPN/proxy before login attempt
```

### Issue 4: Slow Performance

**Symptoms**: Login takes >45 seconds

**Causes**:
- Using "slow" method for long text
- Too many retries
- Excessive verification delays

**Solutions**:
```python
# Use "clipboard" for long text
method="clipboard"  # Instead of "slow"

# Reduce max retries
retry_strategy = RetryStrategy(max_retries=2)  # Instead of 3

# Reduce verification timeout
timeout=5.0  # Instead of 10.0

# Skip optional verifications
verify=False  # In non-critical actions
```

---

## Configuration Reference

### Key Settings (config.py)

```python
# Timing
ANTI_RACE_CONDITION_DELAY = 0.2  # Delay before ADB tap
TAP_EFFECT_WAIT = 0.5            # Wait after tap
TEXT_INPUT_CHAR_DELAY_MIN = 0.08 # Min typing delay
TEXT_INPUT_CHAR_DELAY_MAX = 0.15 # Max typing delay

# Retry
MAX_RETRIES = 3
RETRY_BASE_DELAY = 1.0
RETRY_BACKOFF_MULTIPLIER = 1.5

# Timeouts
ELEMENT_FIND_TIMEOUT = 10.0
PAGE_LOAD_TIMEOUT = 30.0
LOGIN_VERIFICATION_TIMEOUT = 30.0

# Humanization
TYPING_ERROR_RATE = 0.02         # 2% error rate
THINKING_PAUSE_FREQUENCY = (5, 10)  # Every 5-10 chars
```

### Adjusting for Different Scenarios

**Fast Login (sacrifices safety)**:
```python
MAX_RETRIES = 1
ELEMENT_FIND_TIMEOUT = 5.0
method="clipboard"  # For all text input
```

**Safe Login (prioritizes avoiding detection)**:
```python
TEXT_INPUT_CHAR_DELAY_MAX = 0.25  # Slower typing
THINKING_PAUSE_MIN = 0.5          # More pauses
TYPING_ERROR_RATE = 0.05          # 5% error rate
method="slow"  # Always use char-by-char
```

---

## Testing Checklist

### Before Production

- [ ] Unit tests pass (coordinate translation)
- [ ] Integration tests pass (single device)
- [ ] Scale tests pass (3+ devices)
- [ ] Zero CAPTCHA triggers in 20+ login attempts
- [ ] Average login time <30 seconds
- [ ] Error recovery works (retry on transient failures)

### Production Validation

- [ ] Monitor success rate (target 100%)
- [ ] Monitor CAPTCHA rate (target 0%)
- [ ] Monitor average duration (target <30s)
- [ ] Monitor retry frequency (target <3 per attempt)
- [ ] Check logs for errors

---

## Next Steps

1. **Read Full Architecture**: [HYBRID_CDP_ADB_ARCHITECTURE.md](../design/HYBRID_CDP_ADB_ARCHITECTURE.md)
2. **Review Implementation Plan**: [HYBRID_IMPLEMENTATION_ROADMAP.md](../design/HYBRID_IMPLEMENTATION_ROADMAP.md)
3. **Start Phase 1**: Implement foundation layer (coordinate translation + ADB interaction)
4. **Test on Single Device**: Device 988919484344525849
5. **Scale to Production**: Deploy to all 16 devices

---

**Document Version**: 1.0
**Last Updated**: 2025-01-06
**Complexity**: Intermediate
**Time to Implement**: 8-10 hours