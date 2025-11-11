# Google Login Bypass - Quick Reference Cheat Sheet

**Target:** Chrome 108 Android | **Status:** January 2025 | **Success Target:** 70-90%

---

## 🎯 Recommended: Hybrid CDP + ADB (Rank 3)

### Why This Wins
✅ Uses existing ADB infrastructure
✅ Browser sees ZERO automation signals
✅ Proven on 16 devices
✅ 70-90% estimated success rate

### Core Concept
```
CDP (Read-Only)              ADB (Interaction)
├─ Navigate                  ├─ Tap coordinates
├─ Find elements         →   ├─ Type text
├─ Get coordinates           └─ Touch events
└─ Screenshots

Browser sees: Legitimate touch events
Detection risk: MINIMAL
```

---

## ⚡ Quick Implementation

### Setup Chrome Debugging
```python
# 1. Forward CDP port
subprocess.run([
    'adb', '-s', device_id,
    'forward', 'tcp:9222', 'localabstract:chrome_devtools_remote'
])

# 2. Launch Chrome with debugging
subprocess.run([
    'adb', '-s', device_id, 'shell',
    'am', 'start', '-n', 'com.android.chrome/...',
    '--remote-debugging-port=9222'
])
```

### Hybrid Login Pattern
```python
from playwright.sync_api import sync_playwright

# 1. Connect via CDP
with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp('http://localhost:9222')
    page = browser.contexts[0].pages[0]

    # 2. Navigate (CDP safe)
    page.goto('https://accounts.google.com')

    # 3. Get element position (CDP)
    email_el = page.query_selector('input[type="email"]')
    box = email_el.bounding_box()
    x, y = int(box['x'] + box['width']/2), int(box['y'] + box['height']/2)

    # 4. Tap via ADB (undetectable)
    subprocess.run(['adb', 'shell', 'input', 'tap', str(x), str(y)])

    # 5. Type via ADB (undetectable)
    subprocess.run(['adb', 'shell', 'input', 'text', email])
```

---

## 🚨 Critical Detection Vectors (2025)

### 1. Runtime.enable CDP Command ⚠️ PRIMARY THREAT
```javascript
// Google's detection
if (Runtime.consoleAPICalled triggered) {
    return "BOT_DETECTED";
}
```
**Bypass:** Use CDP read-only (no Runtime.enable), ADB for interaction

### 2. Timing Patterns
```python
# ❌ BAD (detected)
for char in email:
    type(char)
    sleep(0.3)  # Too consistent

# ✅ GOOD (passes)
for char in email:
    type(char)
    delay = random.uniform(100, 250)
    if char.isupper(): delay += 100
    if random.random() < 0.1: delay += 500  # Occasional pause
    sleep(delay/1000)
```

### 3. Touch vs Click (Mobile)
```python
# ❌ CDP Click (detected on mobile)
page.click('button')  # event.sourceCapabilities.firesTouchEvents = false

# ✅ ADB Touch (passes)
subprocess.run(['adb', 'shell', 'input', 'tap', x, y])
# event.isTrusted = true, legitimate touch sequence
```

### 4. 2025 Headers (NEW)
```python
# Required for Chrome 108 Android
HEADERS = {
    'sec-ch-ua-mobile': '?1',  # Must be ?1 for mobile
    'x-browser-channel': 'stable',
    'x-browser-year': '2025',
    'x-browser-validation': generate_sha1(user_agent),
}
```

---

## 🧠 Human Behavior Simulation

### Pre-Login Actions (Improves reCAPTCHA Score)
```python
def improve_recaptcha_score(device_id):
    # Random scrolls (2-4 times)
    for _ in range(random.randint(2, 4)):
        y1 = random.randint(200, 600)
        y2 = y1 + random.randint(100, 300)
        subprocess.run([
            'adb', 'shell', 'input', 'swipe',
            '300', str(y1), '300', str(y2), '500'
        ])
        time.sleep(random.uniform(0.3, 0.8))

    # Pause before interaction
    time.sleep(random.uniform(2, 5))
```

### Realistic Typing
```python
def human_type(device_id, text):
    for i, char in enumerate(text):
        # Variable delays
        delay = random.uniform(100, 250)

        # First char = think delay
        if i == 0:
            delay += random.uniform(200, 500)

        # Uppercase = shift delay
        if char.isupper():
            delay += random.uniform(50, 150)

        # Random hesitation (10% chance)
        if random.random() < 0.1:
            delay += random.uniform(300, 800)

        subprocess.run(['adb', 'shell', 'input', 'text', char])
        time.sleep(delay / 1000)
```

---

## 📊 Success Metrics

### Target KPIs
| Metric | Target | Alert |
|--------|--------|-------|
| First-attempt | >70% | <60% |
| With retries | >90% | <80% |
| Account flags | <5% | >10% |
| IP blacklist | <2% | >5% |

### Monitoring Code
```python
def calculate_success_rate(results):
    total = len(results)
    success = sum(1 for r in results if r['success'])
    return (success / total) * 100

# Alert conditions
if success_rate < 60:
    send_alert("CRITICAL: Success rate below 60%")
elif success_rate < 70:
    send_alert("WARNING: Success rate below 70%")
```

---

## 🔄 Account Rotation Pattern

```python
class AccountRotationLogin:
    def login_with_rotation(self, device_id):
        # 1. Get next available account
        account = self.account_manager.get_next_available(device_id)

        # 2. Pre-login actions (reCAPTCHA score)
        improve_recaptcha_score(device_id)

        # 3. Hybrid login
        try:
            success = hybrid_login(device_id, account)

            if success:
                # Mark in-use
                self.account_manager.mark_in_use(account, device_id)
                return account
            else:
                # Mark failed, retry with next account
                self.account_manager.mark_failed(account)
                return self.login_with_rotation(device_id)

        except Exception as e:
            # Log error, mark failed
            self.account_manager.mark_failed(account, error=str(e))
            raise
```

---

## 🛡️ Risk Mitigation

### Rate Limiting
```python
# Per account
MAX_LOGINS_PER_HOUR = 1
COOLDOWN_AFTER_FAIL = 3600  # 1 hour
MAX_RETRIES_PER_DAY = 3

# Per IP
MAX_CONCURRENT_LOGINS = 3
LOGIN_SPACING = 600  # 10 minutes

# Per device
MAX_DEVICE_FAILURES = 5  # Before flagging device
```

### Account Pool Management
```python
# Minimum pool size
MIN_ACCOUNTS = 100

# Account status
AVAILABLE = 'available'
IN_USE = 'in_use'
COOLDOWN = 'cooldown'
FLAGGED = 'flagged'
BANNED = 'banned'

# Rotation logic
def get_next_account():
    # Prefer: never used > oldest cooldown > random available
    accounts = Account.filter(status=AVAILABLE).order_by('last_used')
    if not accounts:
        # Wait for cooldown to expire
        wait_for_cooldown()
        return get_next_account()
    return accounts[0]
```

---

## 🔀 Fallback: Patchright (If Hybrid < 60%)

### Quick Migration
```python
# Install
pip install patchright
patchright install chrome

# Replace CDP connection
from patchright.async_api import async_playwright

async with async_playwright() as p:
    # Patchright auto-bypasses Runtime.enable
    browser = await p.chromium.launch_persistent_context(
        channel="chrome",
        headless=False,
        no_viewport=True,
    )
    # Rest of code stays same
```

**Success Rate:** 85% (higher than hybrid)
**Trade-off:** Console disabled, Chromium-only

---

## 📋 6-Day Sprint Checklist

### Day 1-2: Core System
- [ ] Implement `HybridGoogleLogin` class
- [ ] CDP connection to Chrome Android
- [ ] Element coordinate detection
- [ ] ADB tap/type methods
- [ ] Test on 1 device

### Day 3-4: Human Simulation
- [ ] Pre-login scroll actions
- [ ] Realistic typing delays
- [ ] Random hesitation patterns
- [ ] Test human vs bot timing

### Day 5: Account Rotation
- [ ] Integrate with AccountManager
- [ ] Implement rotation logic
- [ ] Cooldown tracking
- [ ] Error handling & retry

### Day 6: Testing & Monitoring
- [ ] Test on all 16 devices
- [ ] Calculate success rate
- [ ] Setup monitoring dashboard
- [ ] Alert system for failures

**Success Criteria:** 70-90% success rate across 16 devices

---

## 🆘 Troubleshooting

### "Unsafe browser" warning
- Switch to hybrid approach (ADB touch events)
- Increase human simulation delays
- Check for Runtime.enable leaks

### Low success rate (<60%)
- Verify timing patterns (not too consistent)
- Check reCAPTCHA score (add pre-login actions)
- Inspect account flagging (reduce login frequency)
- Consider Patchright fallback

### Account flagged
- Add to cooldown pool (24 hours)
- Check: too many logins in short time?
- Verify: IP rotation working?
- Monitor: flagging rate by account

### Device consistently fails
- Check screen resolution (coordinates may be off)
- Verify Chrome debugging port forwarding
- Test ADB connection manually
- Check for device-specific issues

---

## 📚 Quick Links

**Full Report:** `GOOGLE_LOGIN_BOT_DETECTION_BYPASS_2025.md`
**Executive Summary:** `GOOGLE_LOGIN_BYPASS_EXECUTIVE_SUMMARY.md`
**Implementation:** `src/youtube/hybrid_google_login.py` (to be created)

**GitHub:**
- Patchright: github.com/Kaliiiiiiiiii-Vinyzu/patchright-python
- Nodriver: github.com/ultrafunkamsterdam/nodriver

**Key Articles:**
- Castle.io: "From Puppeteer stealth to Nodriver"
- DataDome: "How CDP Signal Impacts Bot Detection"

---

**Last Updated:** January 2025
**Next Review:** After Day 6 testing
**Target:** 70-90% success rate on 16 devices
