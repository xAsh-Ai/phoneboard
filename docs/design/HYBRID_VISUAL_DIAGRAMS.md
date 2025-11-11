# Hybrid CDP+ADB Visual Diagrams

**Purpose**: Visual reference for architecture, data flow, and error handling

---

## 1. System Architecture

### High-Level Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                        GOOGLE LOGIN REQUEST                          │
│                    (email, password, device_id)                      │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  HYBRID AUTOMATION ORCHESTRATOR                     │
│                                                                     │
│  ┌────────────────────────────────────────────────────────────┐   │
│  │  Google Login Flow (7 Phases)                              │   │
│  │  1. Navigate to Google                                     │   │
│  │  2. Enter email                                            │   │
│  │  3. Click Next (email)                                     │   │
│  │  4. Wait for password page                                 │   │
│  │  5. Enter password                                         │   │
│  │  6. Click Next (password)                                  │   │
│  │  7. Verify login success                                   │   │
│  └────────────────────────────────────────────────────────────┘   │
└──────────────────────────┬──────────────────────────────────────────┘
                           │
           ┌───────────────┴───────────────┐
           │                               │
           ▼                               ▼
┌────────────────────────┐      ┌────────────────────────┐
│   CDP DETECTION LAYER  │      │  ADB INTERACTION LAYER │
│   (Playwright)         │      │  (Android System)      │
│                        │      │                        │
│ ┌────────────────────┐ │      │ ┌────────────────────┐ │
│ │ Find Elements      │─┼──────┼─▶ Tap Coordinates   │ │
│ │ Get Bounding Boxes │ │(x,y) │ │                    │ │
│ └────────────────────┘ │      │ └────────────────────┘ │
│                        │      │                        │
│ ┌────────────────────┐ │      │ ┌────────────────────┐ │
│ │ Verify State       │◀┼──────┼──│ Type Text          │ │
│ │ Check URLs         │ │verify│ │ Press Keys         │ │
│ └────────────────────┘ │      │ └────────────────────┘ │
│                        │      │                        │
│ ┌────────────────────┐ │      │ ┌────────────────────┐ │
│ │ Detect CAPTCHA     │ │      │ │ Swipe Gestures     │ │
│ │ Get Input Values   │ │      │ │                    │ │
│ └────────────────────┘ │      │ └────────────────────┘ │
└────────────────────────┘      └────────────────────────┘
           │                               │
           │       COORDINATION LAYER      │
           └───────────────┬───────────────┘
                           │
                           ▼
           ┌───────────────────────────────┐
           │  - Timing sequences           │
           │  - Coordinate translation     │
           │  - Race condition protection  │
           │  - Retry orchestration        │
           │  - Human-like delays          │
           └───────────────┬───────────────┘
                           │
                           ▼
           ┌───────────────────────────────┐
           │  VERIFICATION LAYER           │
           │  - Post-action checks         │
           │  - State transitions          │
           │  - Error detection            │
           │  - Screenshot capture         │
           └───────────────┬───────────────┘
                           │
                           ▼
           ┌───────────────────────────────┐
           │  LOGIN RESULT                 │
           │  - SUCCESS                    │
           │  - CAPTCHA_DETECTED (FATAL)   │
           │  - TIMEOUT (Recoverable)      │
           │  - ELEMENT_NOT_FOUND          │
           └───────────────────────────────┘
```

---

## 2. Component Interaction Diagram

```
┌─────────────────┐
│ HybridCoordinator│
│                 │
│ Main Orchestrator│
└────────┬────────┘
         │
         │ Uses
         ├──────────────────────────────────────────┐
         │                                          │
         ▼                                          ▼
┌─────────────────┐                      ┌──────────────────────┐
│ CDPDetectionLayer│                      │ ADBInteractionLayer  │
│                 │                      │                      │
│ Responsibilities:│                      │ Responsibilities:    │
│ - find_element  │                      │ - tap_absolute()     │
│ - verify_state  │                      │ - type_text_slow()   │
│ - get_value     │                      │ - type_clipboard()   │
│ - is_captcha    │                      │ - press_key()        │
└────────┬────────┘                      └──────────┬───────────┘
         │                                          │
         │ Uses                                     │ Uses
         ▼                                          ▼
┌─────────────────┐                      ┌──────────────────────┐
│ Playwright Page │                      │ ADB Shell Commands   │
│                 │                      │                      │
│ - page.locator()│                      │ adb shell input tap  │
│ - page.evaluate │                      │ adb shell input text │
│ - page.url      │                      │ adb shell wm size    │
└─────────────────┘                      └──────────────────────┘


┌─────────────────────────────────────────────────────────────┐
│              SHARED BY BOTH LAYERS                          │
│                                                             │
│  ┌────────────────────────────────────────────────────┐   │
│  │ CoordinateTranslator                               │   │
│  │                                                    │   │
│  │ viewport_to_adb(BoundingBox) → ADBCoordinates    │   │
│  │                                                    │   │
│  │ Accounts for:                                     │   │
│  │ - Scroll position (scrollX, scrollY)              │   │
│  │ - Device pixel ratio (DPR)                        │   │
│  │ - Screen dimensions (width, height)               │   │
│  └────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Complete Data Flow (Email Input Example)

```
┌─────────────────────────────────────────────────────────────────────┐
│ PHASE 2: Enter Email                                                │
└─────────────────────────────────────────────────────────────────────┘

Step 1: Find Element
────────────────────────────────────────────────────────────────────
  USER INPUT:
    selector = 'input[type="email"]'

  CDP DETECTION LAYER:
    await page.locator(selector).bounding_box()
        ↓
    Returns: BoundingBox(x=100, y=200, width=300, height=50)


Step 2: Update Viewport Info
────────────────────────────────────────────────────────────────────
  COORDINATE TRANSLATOR:
    await page.evaluate("""
        () => ({
            scrollX: window.scrollX,
            scrollY: window.scrollY,
            devicePixelRatio: window.devicePixelRatio
        })
    """)
        ↓
    Updates: scrollX=0, scrollY=0, DPR=1.0


Step 3: Translate Coordinates
────────────────────────────────────────────────────────────────────
  COORDINATE TRANSLATOR:
    viewport_center_x = 100 + 300/2 = 250
    viewport_center_y = 200 + 50/2 = 225

    page_x = 250 + scrollX(0) = 250
    page_y = 225 + scrollY(0) = 225

    absolute_x = 250 * DPR(1.0) = 250
    absolute_y = 225 * DPR(1.0) = 225
        ↓
    Returns: ADBCoordinates(x=250, y=225)


Step 4: Anti-Race-Condition Delay
────────────────────────────────────────────────────────────────────
  COORDINATION LAYER:
    await asyncio.sleep(0.2)  # Let page settle


Step 5: Re-Verify Element Position (Optional)
────────────────────────────────────────────────────────────────────
  CDP DETECTION LAYER:
    bounds_recheck = await find_element_bounds(selector)

    if bounds_recheck != bounds:
        # Element moved, retry detection
        return ELEMENT_MOVED


Step 6: Execute ADB Tap
────────────────────────────────────────────────────────────────────
  ADB INTERACTION LAYER:
    # Add humanization jitter
    x = 250 + random.randint(-3, 3) = 252
    y = 225 + random.randint(-3, 3) = 223

    # Human-like delay
    time.sleep(random.uniform(0.1, 0.3))

    # Execute tap
    adb -s 988919484344525849 shell input tap 252 223


Step 7: Wait for Tap to Register
────────────────────────────────────────────────────────────────────
  COORDINATION LAYER:
    await asyncio.sleep(0.5)


Step 8: Verify Input Focused
────────────────────────────────────────────────────────────────────
  CDP DETECTION LAYER:
    is_focused = await page.evaluate("""
        document.querySelector('input[type="email"]') === document.activeElement
    """)
        ↓
    Returns: True (SUCCESS) or False (RETRY)


Step 9: Type Email (Character by Character)
────────────────────────────────────────────────────────────────────
  ADB INTERACTION LAYER:
    email = "test@gmail.com"

    for char in email:
        # Type single character
        adb -s 988919484344525849 shell input text {char}

        # Human-like delay
        time.sleep(random.uniform(0.08, 0.15))

        # Occasional thinking pause
        if chars_since_pause >= random.randint(5, 10):
            time.sleep(random.uniform(0.3, 0.5))


Step 10: Verify Input Value
────────────────────────────────────────────────────────────────────
  CDP DETECTION LAYER:
    actual_value = await page.evaluate("""
        document.querySelector('input[type="email"]').value
    """)
        ↓
    Expected: "test@gmail.com"
    Actual:   "test@gmail.com"
        ↓
    Returns: True (SUCCESS)


Step 11: Return Result
────────────────────────────────────────────────────────────────────
  COORDINATION LAYER:
    return HybridActionResult(
        result=ActionResult.SUCCESS,
        duration=3.2,  # seconds
        retries_used=0
    )
```

---

## 4. Coordinate Translation Visual

```
┌────────────────────────────────────────────────────────────────────┐
│                        BROWSER VIEWPORT                            │
│  (What CDP sees)                                                   │
│                                                                    │
│  Origin (0, 0)                                                     │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │  Address Bar (Chrome UI - not in viewport)                   │ │
│  ├──────────────────────────────────────────────────────────────┤ │
│  │                                                              │ │
│  │   Element Bounding Box (from CDP):                          │ │
│  │   ┌──────────────────────┐                                  │ │
│  │   │  x=100, y=200       │                                  │ │
│  │   │  width=300          │                                  │ │
│  │   │  height=50          │                                  │ │
│  │   │                      │                                  │ │
│  │   │  Center: (250, 225) │ ← We want to tap here           │ │
│  │   └──────────────────────┘                                  │ │
│  │                                                              │ │
│  │                                                              │ │
│  └──────────────────────────────────────────────────────────────┘ │
│                                                                    │
│  Viewport might be scrolled (scrollX, scrollY)                    │
│  Viewport might be zoomed (devicePixelRatio)                      │
└────────────────────────────────────────────────────────────────────┘

                            ↓
                   COORDINATE TRANSLATION
                            ↓

┌────────────────────────────────────────────────────────────────────┐
│                    PHYSICAL ANDROID SCREEN                         │
│  (What ADB sees)                                                   │
│                                                                    │
│  Origin (0, 0)                                                     │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │  Status Bar (20dp)                                           │ │
│  ├──────────────────────────────────────────────────────────────┤ │
│  │  Chrome Address Bar (56dp)                                   │ │
│  ├──────────────────────────────────────────────────────────────┤ │
│  │                                                              │ │
│  │                                                              │ │
│  │                                                              │ │
│  │              Tap Location: (250, 225)                        │ │
│  │                      ↓                                       │ │
│  │                      ● ← ADB tap here                        │ │
│  │                                                              │ │
│  │                                                              │ │
│  │                                                              │ │
│  │                                                              │ │
│  │                                                              │ │
│  └──────────────────────────────────────────────────────────────┘ │
│                                                                    │
│  Physical size: 1080 x 1920 pixels (Samsung SM-G9550)            │
└────────────────────────────────────────────────────────────────────┘


TRANSLATION FORMULA:
────────────────────────────────────────────────────────────────────
viewport_center_x = bounds.x + bounds.width / 2
viewport_center_y = bounds.y + bounds.height / 2

page_x = viewport_center_x + scrollX
page_y = viewport_center_y + scrollY

absolute_x = page_x * devicePixelRatio
absolute_y = page_y * devicePixelRatio

# Clamp to screen boundaries
absolute_x = max(0, min(absolute_x, screen_width))
absolute_y = max(0, min(absolute_y, screen_height))
```

---

## 5. Error Handling Flow

```
                     ┌─────────────────┐
                     │  Execute Action │
                     └────────┬────────┘
                              │
                              ▼
                     ┌─────────────────┐
                     │  Action Result? │
                     └────────┬────────┘
                              │
              ┌───────────────┼───────────────┐
              │               │               │
              ▼               ▼               ▼
     ┌────────────┐  ┌────────────┐  ┌────────────┐
     │  SUCCESS   │  │  RECOVERABLE│  │   FATAL    │
     │            │  │   ERROR     │  │   ERROR    │
     └─────┬──────┘  └─────┬──────┘  └─────┬──────┘
           │               │               │
           │               │               │
           ▼               ▼               ▼
     ┌────────────┐  ┌────────────┐  ┌────────────┐
     │ Continue   │  │ Retry?     │  │ Abort      │
     │ to next    │  │            │  │ immediately│
     │ step       │  └─────┬──────┘  │            │
     └────────────┘        │         │ - CAPTCHA  │
                           │         │ - Suspended│
           ┌───────────────┼─────────┤ - Invalid  │
           │               │         └────────────┘
           ▼               ▼
     ┌────────────┐  ┌────────────┐
     │ Retries    │  │ Max        │
     │ < Max?     │  │ Retries    │
     │            │  │ Reached    │
     └─────┬──────┘  └─────┬──────┘
           │               │
      YES  │          NO   │
           │               │
           ▼               ▼
     ┌────────────┐  ┌────────────┐
     │ Wait with  │  │ Return     │
     │ exponential│  │ FAILURE    │
     │ backoff    │  │            │
     └─────┬──────┘  └────────────┘
           │
           │
           └────────► (Back to Execute Action)


RECOVERABLE ERRORS:
────────────────────────────────────────────────────────────────────
1. ELEMENT_NOT_FOUND
   → Wait 1s, retry detection

2. ELEMENT_MOVED
   → Wait 500ms, re-detect element position

3. TIMEOUT
   → Increase timeout, retry

4. ADB_ERROR
   → Verify ADB connection, retry command

5. SESSION_DROPPED
   → Reconnect CDP session, retry


FATAL ERRORS (Abort Immediately):
────────────────────────────────────────────────────────────────────
1. CAPTCHA_DETECTED
   → Bot detection triggered
   → Switch to next account
   → Mark account as flagged

2. ACCOUNT_SUSPENDED
   → Account locked by Google
   → Remove from rotation

3. INVALID_CREDENTIALS
   → Wrong password (after 3 retries)
   → Update account database
```

---

## 6. Retry Strategy Visual

```
EXPONENTIAL BACKOFF:
────────────────────────────────────────────────────────────────────

Attempt 1:  Execute immediately
            ↓ (fails)
            │
            ▼
            Calculate delay = 1.0 * (1.5^0) = 1.0s
            ↓
            Wait 1.0 seconds
            ↓

Attempt 2:  Execute retry
            ↓ (fails)
            │
            ▼
            Calculate delay = 1.0 * (1.5^1) = 1.5s
            ↓
            Wait 1.5 seconds
            ↓

Attempt 3:  Execute retry
            ↓ (fails)
            │
            ▼
            Calculate delay = 1.0 * (1.5^2) = 2.25s
            ↓
            Wait 2.25 seconds
            ↓

Attempt 4:  Execute retry
            ↓ (success or final failure)
            │
            ▼
            Return result


CONFIGURATION:
────────────────────────────────────────────────────────────────────
max_retries = 3
base_delay = 1.0 seconds
backoff_multiplier = 1.5
max_delay = 10.0 seconds

delay = min(base_delay * (multiplier ^ attempt), max_delay)


TIMING VISUALIZATION:
────────────────────────────────────────────────────────────────────
Time (seconds):  0    1    2    3    4    5    6    7    8    9
                 │    │    │    │    │    │    │    │    │    │
Attempt 1:       ●─────────────────── (fails)
                      │
                      ├─── Wait 1.0s ───●
                                        │
Attempt 2:                              ●────────────── (fails)
                                             │
                                             ├─── Wait 1.5s ───●
                                                               │
Attempt 3:                                                     ●────────── (fails)
                                                                    │
                                                                    ├─ Wait 2.25s ─●
                                                                                  │
Attempt 4:                                                                        ●── (success)

Total time: ~8 seconds for 4 attempts
```

---

## 7. Text Input Method Decision Tree

```
                        ┌─────────────────┐
                        │  Input Text?    │
                        └────────┬────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │ Check length    │
                        └────────┬────────┘
                                 │
                  ┌──────────────┼──────────────┐
                  │                             │
             len > 50?                      len ≤ 50?
                  │                             │
                  ▼                             ▼
         ┌─────────────────┐          ┌─────────────────┐
         │ Use CLIPBOARD   │          │ Check charset   │
         │                 │          └────────┬────────┘
         │ Fast: 300ms     │                   │
         │ Unicode: Yes    │    ┌──────────────┼──────────────┐
         └─────────────────┘    │                             │
                           Contains                      All ASCII?
                           Unicode?                            │
                                │                             ▼
                                ▼                    ┌─────────────────┐
                       ┌─────────────────┐           │ Check field type│
                       │ Use CLIPBOARD   │           └────────┬────────┘
                       │                 │                    │
                       │ Unicode: Yes    │     ┌──────────────┼──────────────┐
                       └─────────────────┘     │                             │
                                          Password?                     Not password?
                                               │                             │
                                               ▼                             ▼
                                      ┌─────────────────┐          ┌─────────────────┐
                                      │ Use SLOW        │          │ Use SLOW        │
                                      │                 │          │                 │
                                      │ Most human-like │          │ Default safe    │
                                      │ 80-150ms/char   │          │ 80-150ms/char   │
                                      └─────────────────┘          └─────────────────┘


METHOD CHARACTERISTICS:
────────────────────────────────────────────────────────────────────

SLOW (Character-by-Character):
  - Speed: 80-150ms per character
  - Detection risk: Very Low
  - Unicode support: Partial (clipboard for non-ASCII)
  - Humanization:
    * Random inter-character delays
    * Occasional thinking pauses (300-500ms)
    * Typing errors (2% chance per word)
    * Longer pauses after spaces

CLIPBOARD (Paste):
  - Speed: 300ms total
  - Detection risk: Medium
  - Unicode support: Yes (full)
  - Humanization:
    * Pre-paste delay (100ms)
    * Post-paste delay (300ms)
    * No character delays (instant paste)

AUTO (Smart Selection):
  - Analyzes text characteristics
  - Chooses SLOW or CLIPBOARD automatically
  - Balances speed and safety
```

---

## 8. Human-Like Timing Patterns

```
TYPING TIMING VISUALIZATION:
────────────────────────────────────────────────────────────────────

Text: "test@gmail.com"

Time (ms):  0   100  200  300  400  500  600  700  800  900  1000
            │   │    │    │    │    │    │    │    │    │    │
            ↓   ↓    ↓    ↓    ↓    ↓    ↓    ↓    ↓    ↓    ↓

't'         ●
             ├─ 120ms ─┐
'e'                    ●
                        ├─ 95ms ─┐
's'                              ●
                                  ├─ 140ms ─┐
't'                                          ●
                                              ├─ 180ms ─┐
'@'                                                      ● (special char, longer pause)
                                                          ├─ 105ms ─┐
'g'                                                                  ●
                                                                      ├─ 430ms ─┐
'm'                                                                               ● (thinking pause!)
                                                                                   ├─ 85ms ─┐
'a'                                                                                          ●
...

CHARACTERISTICS:
────────────────────────────────────────────────────────────────────
- Base delay: 80-150ms (randomized per character)
- Special characters: +50-100ms extra
- Thinking pauses: 300-500ms (every 5-10 characters)
- Space characters: +50-100ms extra
- Total time for "test@gmail.com": ~2.5 seconds


TAP TIMING VISUALIZATION:
────────────────────────────────────────────────────────────────────

Time (ms):  0   100  200  300  400  500
            │   │    │    │    │    │
            ↓   ↓    ↓    ↓    ↓    ↓

Detect      ●
element      │
             ├─ 200ms ─┐ (anti-race-condition delay)
             │         │
Re-verify              ●
position                │
                        ├─ 150ms ─┐ (human reaction time)
                        │         │
Execute tap                       ●
                                   │
                                   ├─ 500ms ─┐ (wait for UI response)
                                   │         │
Verify                                       ●
success


CHARACTERISTICS:
────────────────────────────────────────────────────────────────────
- Pre-tap delay: 100-300ms (randomized)
- Tap jitter: ±3 pixels (not perfect center)
- Post-tap wait: 500ms (UI needs time to respond)
- Verification timeout: 10 seconds
```

---

## 9. Complete Google Login Flow Visual

```
┌────────────────────────────────────────────────────────────────────┐
│                     GOOGLE LOGIN FLOW                              │
│                    (7 Phases, ~25 seconds)                         │
└────────────────────────────────────────────────────────────────────┘

PHASE 1: Navigate to Google Login
────────────────────────────────────────────────────────────────────
  [CDP] page.goto("https://accounts.google.com/signin")
         ↓
  [CDP] Wait for networkidle
         ↓
  [CDP] Check for baseline CAPTCHA
         ↓
  Status: Ready for email input


PHASE 2: Enter Email
────────────────────────────────────────────────────────────────────
  [CDP] Find email input: 'input[type="email"]'
         ↓
  [COORD] Translate viewport coords → ADB coords
         ↓
  [ADB] Tap email input at (x, y)
         ↓
  [CDP] Verify input is focused
         ↓
  [ADB] Type email character-by-character
         "t" ─ 120ms ─ "e" ─ 95ms ─ "s" ─ 140ms ─ "t" ─ ...
         ↓
  [CDP] Verify input value matches
         ↓
  Status: Email entered successfully


PHASE 3: Click Next Button (Email)
────────────────────────────────────────────────────────────────────
  [HUMAN] Random pause: 500-1000ms (thinking time)
         ↓
  [CDP] Find Next button: 'button:has-text("Next")'
         ↓
  [COORD] Translate button coords
         ↓
  [ADB] Tap Next button
         ↓
  [CDP] Wait for navigation to password page
         ↓
  Status: Password page loading


PHASE 4: Wait for Password Page
────────────────────────────────────────────────────────────────────
  [CDP] Wait for password input: 'input[type="password"]'
         ↓
  [CDP] Check for error messages
         - "Couldn't find your Google Account" = FAIL
         - CAPTCHA = FATAL
         ↓
  [HUMAN] Random pause: 1500-2500ms (page load time)
         ↓
  Status: Password page ready


PHASE 5: Enter Password
────────────────────────────────────────────────────────────────────
  [CDP] Find password input
         ↓
  [COORD] Translate coords
         ↓
  [ADB] Tap password input
         ↓
  [CDP] Verify focused
         ↓
  [ADB] Type password (SLOW method for max security)
         "P" ─ 130ms ─ "a" ─ 105ms ─ "s" ─ 420ms ─ (thinking) ─ ...
         ↓
  [CDP] Verify password value (masked as "••••••••")
         ↓
  Status: Password entered


PHASE 6: Click Next Button (Password)
────────────────────────────────────────────────────────────────────
  [HUMAN] Random pause: 1000-2000ms (thinking before submit)
         ↓
  [CDP] Find Next button
         ↓
  [ADB] Tap Next button
         ↓
  [CDP] Wait for navigation away from accounts.google.com
         ↓
  Status: Submitting credentials


PHASE 7: Verify Login Success
────────────────────────────────────────────────────────────────────
  [CDP] Check current URL every 1 second (max 30 seconds)
         ↓
  Success indicators:
    - URL contains "myaccount.google.com"
    - URL no longer contains "accounts.google.com"
         ↓
  Failure indicators:
    - CAPTCHA detected = FATAL
    - "Wrong password" message = FAIL
    - Timeout (30 seconds) = FAIL
         ↓
  Status: LOGIN SUCCESS
         ↓
  Return: HybridActionResult(result=SUCCESS, duration=25.3s, retries=0)


TOTAL TIME: ~25 seconds (with human-like delays)
RETRIES: 0 (if all steps succeed)
CAPTCHA: 0 (hybrid approach avoids detection)
```

---

## 10. Success Metrics Dashboard

```
┌────────────────────────────────────────────────────────────────────┐
│                   HYBRID LOGIN MONITORING DASHBOARD                │
└────────────────────────────────────────────────────────────────────┘

PERFORMANCE METRICS:
────────────────────────────────────────────────────────────────────
┌─────────────────────┬──────────┬──────────┬──────────┐
│ Metric              │ Current  │ Target   │ Status   │
├─────────────────────┼──────────┼──────────┼──────────┤
│ Success Rate        │ 100%     │ 100%     │ ✓ PASS   │
│ Average Duration    │ 27.3s    │ <30s     │ ✓ PASS   │
│ CAPTCHA Rate        │ 0%       │ 0%       │ ✓ PASS   │
│ Retry Frequency     │ 2.1/login│ <3       │ ✓ PASS   │
└─────────────────────┴──────────┴──────────┴──────────┘

SCALE METRICS:
────────────────────────────────────────────────────────────────────
┌─────────────────────┬──────────┬──────────┬──────────┐
│ Metric              │ Current  │ Target   │ Status   │
├─────────────────────┼──────────┼──────────┼──────────┤
│ Concurrent Devices  │ 16       │ 16       │ ✓ PASS   │
│ Logins per Minute   │ 14.2     │ 16       │ ⚠ WARN   │
│ Memory Usage/Device │ 1.8GB    │ <2GB     │ ✓ PASS   │
│ CDP Session Uptime  │ 99.7%    │ >99%     │ ✓ PASS   │
└─────────────────────┴──────────┴──────────┴──────────┘

ERROR DISTRIBUTION (Last 100 Attempts):
────────────────────────────────────────────────────────────────────
Element Not Found:     ████░░░░░░ (8%)
Element Moved:         ██░░░░░░░░ (4%)
Timeout:               ███░░░░░░░ (6%)
ADB Error:             █░░░░░░░░░ (2%)
CAPTCHA:               ░░░░░░░░░░ (0%)  ← TARGET: 0%
Session Drop:          ░░░░░░░░░░ (0%)

DEVICE STATUS:
────────────────────────────────────────────────────────────────────
Device 988919484344525849: ✓ Online  | Last login: 12s ago | Success: 10/10
Device 988919481234567890: ✓ Online  | Last login: 23s ago | Success: 9/10
Device 988919489876543210: ✓ Online  | Last login: 8s ago  | Success: 10/10
...
(16 devices total)

ALERTS:
────────────────────────────────────────────────────────────────────
[2025-01-06 14:32:15] ⚠ Warning: Success rate dropped to 94% (threshold: 90%)
[2025-01-06 14:25:03] ℹ Info: Device 988919484344525849 reconnected CDP
[2025-01-06 14:18:42] ℹ Info: All 16 devices logged in successfully
```

---

**End of Visual Diagrams Document**

These diagrams provide visual reference for:
1. System architecture and component interactions
2. Complete data flow with coordinates
3. Error handling and retry logic
4. Timing patterns and humanization
5. Complete login flow walkthrough
6. Success metrics monitoring

Refer to these diagrams during implementation and debugging.

---

**Document Version**: 1.0
**Last Updated**: 2025-01-06
**Related Documents**:
- [HYBRID_CDP_ADB_ARCHITECTURE.md](HYBRID_CDP_ADB_ARCHITECTURE.md)
- [HYBRID_IMPLEMENTATION_ROADMAP.md](HYBRID_IMPLEMENTATION_ROADMAP.md)
- [HYBRID_QUICK_START.md](../guides/HYBRID_QUICK_START.md)