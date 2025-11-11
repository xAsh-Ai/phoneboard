# PhoneBoard Brand Voice Transformation Guide

> **Mission**: Transform PhoneBoard from "technical tool for IT professionals" to "friendly assistant anyone can use"

**Target Reading Level**: 8th grade or lower
**Tone**: Like texting a helpful friend who knows tech
**Voice**: Confident, supportive, never condescending

---

## Table of Contents

1. [Brand Voice Guidelines](#brand-voice-guidelines)
2. [Technical Terms Audit & Replacements](#technical-terms-audit--replacements)
3. [Error Message Transformations](#error-message-transformations)
4. [UI Copy Templates](#ui-copy-templates)
5. [Tone Examples by Scenario](#tone-examples-by-scenario)
6. [Writing Checklist](#writing-checklist)

---

## Brand Voice Guidelines

### Core Principles

#### 1. Talk Like a Friend (Not a Manual)

**Bad**: "Execute device initialization protocol"
**Good**: "Let's set up your phones"

**Bad**: "Deployment failed with error code 403"
**Good**: "Hmm, couldn't connect. Want to try again?"

#### 2. Show, Don't Tell

**Bad**: "Click the button to proceed"
**Good**: "Ready? Click 'Start Setup'"

**Bad**: "An error has occurred"
**Good**: "Oops! Something went wrong. Here's how to fix it:"

#### 3. Be Specific, Not Generic

**Bad**: "Process completed successfully"
**Good**: "Great! All 12 phones are ready to go"

**Bad**: "Operation in progress"
**Good**: "Setting up phone #3 of 12... almost there!"

#### 4. Guide, Don't Gatekeep

**Bad**: "ADB path not configured"
**Good**: "Let me help you set up ADB. Click here to auto-install"

**Bad**: "Invalid credentials"
**Good**: "Double-check your email and password. Typos happen!"

---

### Voice Attributes

| Attribute | What It Means | Example |
|-----------|---------------|---------|
| **Friendly** | Warm without being fake | "Welcome back!" not "Greetings, user" |
| **Clear** | Say it simply | "Turn on" not "Enable" |
| **Helpful** | Always show next steps | "Here's what to do next:" |
| **Patient** | No judgment for errors | "No worries, let's try again" |
| **Confident** | We know what we're doing | "I'll handle this for you" |
| **Encouraging** | Celebrate small wins | "Nice! 3 phones connected" |

---

### Anti-Patterns to Avoid

❌ **Jargon without explanation**
"Initialize ADB daemon" → "Start the phone connection system"

❌ **Passive voice**
"Configuration will be updated" → "I'll update the settings"

❌ **Negative framing**
"Don't proceed without backup" → "Quick tip: Save your work first"

❌ **Blame language**
"You entered wrong password" → "Password didn't match. Try again?"

❌ **Overwhelming detail**
"Exception 0x8007045D at line 237" → "Connection lost. Reconnecting..."

❌ **Cold efficiency**
"OK" → "Got it!" or "Sounds good!"

---

## Technical Terms Audit & Replacements

### Category: Device Management

| # | Before (Technical) | After (Friendly) | Rationale | Reading Level |
|---|-------------------|------------------|-----------|---------------|
| 1 | **ADB (Android Debug Bridge)** | Phone Connection System | Users don't need to know it's called ADB | 5th grade |
| 2 | **Device Serial Number** | Phone ID | "Serial" sounds industrial | 4th grade |
| 3 | **USB Debugging** | Developer Mode | More recognizable term | 6th grade |
| 4 | **디바이스 스캔** | Find Phones | Direct action verb | 3rd grade |
| 5 | **디바이스 표준화** | Make All Screens Match | Explains what it actually does | 5th grade |
| 6 | **디스플레이 표준화** | Match Screen Sizes | Clear outcome | 5th grade |
| 7 | **USB 허가** | Allow Phone Connection | What user actually does | 5th grade |

**Tooltip Example**:
```
Before: "디바이스 표준화"
After: "Make All Screens Match"
Tooltip: "Sets the same screen size and text size on all phones. Takes about 1 minute."
```

---

### Category: Network & VPN

| # | Before (Technical) | After (Friendly) | Rationale | Reading Level |
|---|-------------------|------------------|-----------|---------------|
| 8 | **NekoBox** | VPN App | Use generic term with explanation | 4th grade |
| 9 | **NekoBox 배포 (Robust)** | Set Up VPN (Reliable) | Remove brand name, keep benefit | 6th grade |
| 10 | **VPN 프로필** | VPN Settings | "Profile" is technical | 5th grade |
| 11 | **프록시 서버** | Connection Relay | Explain function | 7th grade |
| 12 | **IP 변경** | Change Location | What it means to user | 5th grade |
| 13 | **네트워크 우회** | Safe Connection | Benefit-focused | 5th grade |
| 14 | **연결 검증** | Check Connection | Action verb | 4th grade |

**Button Example**:
```
Before: [NekoBox 배포 (Robust)]
After: [🌐 Set Up VPN (Reliable)]
Tooltip: "Automatically sets up secure connections on all phones. Takes 30 seconds per phone."
```

---

### Category: Automation & Recovery

| # | Before (Technical) | After (Friendly) | Rationale | Reading Level |
|---|-------------------|------------------|-----------|---------------|
| 15 | **UI Automator** | Auto-Click System | What it actually does | 6th grade |
| 16 | **Level 1, Level 2, Level 3** | Method 1, Method 2, Method 3 | "Level" implies difficulty | 5th grade |
| 17 | **Level 2: UI Automator 방식** | **Smart Auto (Recommended)** | Benefit + recommendation | 6th grade |
| 18 | **Level 3: Fixed Coordinates** | **Quick Mode** | Focus on benefit | 4th grade |
| 19 | **Level 4: 반자동 복구** | **Guided Mode** | Clearer what it means | 5th grade |
| 20 | **복구 시작** | Fix Now | Direct action | 3rd grade |
| 21 | **YouTube 데이터 초기화 (pm clear)** | **Reset YouTube App** | Remove technical code | 6th grade |
| 22 | **계정 인증 요청** | Login Help Needed | What user needs to do | 5th grade |

**Recovery Level Examples**:
```
Before: "Level 2: UI Automator 방식 (권장)"
After: "Smart Auto (Recommended)"
Description: "Automatically finds and clicks buttons. Works even if your phone screen looks different."
```

---

### Category: YouTube & Accounts

| # | Before (Technical) | After (Friendly) | Rationale | Reading Level |
|---|-------------------|------------------|-----------|---------------|
| 23 | **계정 할당** | Assign Accounts | More common verb | 6th grade |
| 24 | **로그인 제어** | Login Manager | Clearer purpose | 5th grade |
| 25 | **YouTube APK** | YouTube Installer | "APK" is Android jargon | 7th grade |
| 26 | **자동 설치** | Auto-Install | Keep simple | 5th grade |
| 27 | **계정 정보 파일 (JSON)** | Account List File | No need for "JSON" | 6th grade |

**Account Management Example**:
```
Before: "계정 할당"
After: "Assign Accounts to Phones"
Tooltip: "Choose which Google account each phone will use"
```

---

### Category: Status & Progress

| # | Before (Technical) | After (Friendly) | Rationale | Reading Level |
|---|-------------------|------------------|-----------|---------------|
| 28 | **대기중인 작업** | Waiting Tasks | Direct | 5th grade |
| 29 | **실행중** | Working On It | More human | 4th grade |
| 30 | **완료** | Done | Shortest possible | 3rd grade |
| 31 | **진행률** | Progress | Common word | 6th grade |
| 32 | **상태** | Status | Keep it, but add icons | 5th grade |
| 33 | **연결됨** | Connected ✓ | Add visual confirmation | 5th grade |
| 34 | **오류** | Problem ⚠️ | Less scary | 4th grade |

---

## Error Message Transformations

### Principles for Error Messages

1. **Start with empathy**: "Oops!" "Hmm..." "Uh-oh"
2. **Explain what happened** (in plain English)
3. **Provide 2-3 solutions** (ordered by likelihood)
4. **Include action buttons** (not just "OK")
5. **Never blame the user**

---

### Error #1: ADB Not Found

#### Before (Current)
```
❌ "ADB not found"
[OK]
```

**Problems**:
- What is ADB?
- What should I do?
- Just says "OK" but nothing is okay

#### After (Friendly)
```
⚠️ Can't Find Phone Connection Tool

I need a program called ADB to talk to your phones,
but I can't find it on your computer.

Want me to install it for you?

[Auto-Install (Recommended)] [Install Manually] [Cancel]
```

**Improvements**:
- Explains what ADB is (phone connection tool)
- Offers solution immediately
- Multiple paths forward
- No technical jargon

**Reading Level**: 5th grade

---

### Error #2: No Devices Connected

#### Before (Current)
```
❌ "No devices detected"
[OK]
```

#### After (Friendly)
```
🔌 No Phones Found

I looked but couldn't find any phones connected to your computer.

Here's what to check:
• Are the USB cables plugged in?
• Is Developer Mode turned on? (Check Settings > About Phone)
• Did you approve the connection on each phone?

[Check Again] [Show Me How] [Cancel]
```

**Improvements**:
- Gives specific troubleshooting steps
- Provides help resource
- Encouraging tone

**Reading Level**: 5th grade

---

### Error #3: UI Element Not Found

#### Before (Current)
```
❌ "복구 실패: UI 요소를 찾을 수 없음"
[확인]
```

**Problems**:
- "UI 요소" is technical
- No solution provided
- User doesn't know what to do next

#### After (Friendly)
```
😕 Couldn't Find the Button

Your phone's screen looks different than expected,
so I couldn't find the button to click.

This happens sometimes when YouTube updates.

What would you like to do?

[Try Quick Mode Instead] [Try Again] [Fix Manually]
```

**Improvements**:
- Explains the problem simply
- Normalizes the error ("happens sometimes")
- Offers 3 clear alternatives
- No blame

**Reading Level**: 5th grade

---

### Error #4: Connection Timeout

#### Before (Current)
```
❌ "Timeout: 30초 초과"
[확인]
```

#### After (Friendly)
```
⏱️ Taking Too Long

The phone didn't respond within 30 seconds.
It might be busy or the connection is slow.

Let's try:
• Wait a bit and try again (recommended)
• Restart the phone
• Check your internet connection

[Wait & Retry] [Restart Phone] [Cancel]
```

**Improvements**:
- Explains why timeout matters
- Gives context (30 seconds)
- Multiple solutions with recommendation
- Action buttons match solutions

**Reading Level**: 5th grade

---

### Error #5: Wrong Password

#### Before (Current)
```
❌ "Invalid credentials"
[OK]
```

#### After (Friendly)
```
🔑 Password Didn't Match

The email or password you entered didn't work.

Quick tips:
• Check for typos (happens to everyone!)
• Make sure Caps Lock is off
• Try copying and pasting

[Try Again] [Show Password] [Reset Password]
```

**Improvements**:
- Friendly emoji
- Normalizes mistakes
- Helpful suggestions
- "Show Password" option

**Reading Level**: 4th grade

---

### Error #6: VPN Setup Failed

#### Before (Current)
```
❌ "NekoBox 배포 실패"
[확인]
```

#### After (Friendly)
```
🌐 VPN Setup Didn't Work

Couldn't set up the secure connection on this phone.

Common fixes:
• Make sure the VPN app is installed
• Check if the phone has internet
• Try restarting the phone

Want to try again or skip this phone?

[Try Again] [Skip This Phone] [Get Help]
```

**Improvements**:
- Explains what "배포" means (setup)
- Actionable troubleshooting
- Option to skip and continue
- Help resource available

**Reading Level**: 6th grade

---

### Error #7: YouTube Not Installed

#### Before (Current)
```
❌ "YouTube APK not found on device"
[OK]
```

#### After (Friendly)
```
📱 YouTube App Missing

This phone doesn't have YouTube installed yet.

Should I install it for you?

[Auto-Install YouTube] [I'll Install Manually] [Cancel]
```

**Improvements**:
- Clear problem statement
- Immediate solution
- User still has control

**Reading Level**: 4th grade

---

### Error #8: Account Login Failed

#### Before (Current)
```
❌ "로그인 실패: 계정 검증 실패"
[확인]
```

#### After (Friendly)
```
🚫 Couldn't Log In

Google didn't accept the account credentials.

This might mean:
• The password was recently changed
• Google needs verification (check email)
• The account has security settings blocking automation

[Check Account] [Update Password] [Skip for Now]
```

**Improvements**:
- Multiple possible causes explained
- Next steps are clear
- No blame or shame

**Reading Level**: 6th grade

---

### Error #9: Disk Space Low

#### Before (Current)
```
❌ "Insufficient storage space"
[OK]
```

#### After (Friendly)
```
💾 Phone Storage Almost Full

This phone needs at least 500 MB free to work properly,
but it only has 200 MB left.

You can:
• Clear the cache (automatic)
• Remove old downloads
• Delete unused apps

[Auto-Clean Cache] [Open Phone Settings] [Continue Anyway]
```

**Improvements**:
- Shows actual numbers
- Explains requirement clearly
- Offers automated solution
- Still allows override

**Reading Level**: 5th grade

---

### Error #10: Network Connection Lost

#### Before (Current)
```
❌ "Network error"
[OK]
```

#### After (Friendly)
```
📡 Internet Connection Lost

The phone lost its internet connection.

Quick checks:
• Is WiFi still connected?
• Did the VPN disconnect?
• Is your router working?

[Reconnect] [Check Settings] [Cancel]
```

**Improvements**:
- Specific problem (not just "error")
- Troubleshooting checklist
- Action-oriented buttons

**Reading Level**: 5th grade

---

## UI Copy Templates

### Template #1: Button Labels

**Pattern**: [Icon] + [Action Verb] + [Optional Context]

#### Examples:

```
❌ Before: "NekoBox 배포 (Robust)"
✅ After:  "🌐 Set Up VPN (Reliable)"

❌ Before: "디스플레이 표준화"
✅ After:  "📱 Match Screen Sizes"

❌ Before: "YouTube 데이터 초기화"
✅ After:  "🔄 Reset YouTube App"

❌ Before: "복구 시작"
✅ After:  "🔧 Fix Now"

❌ Before: "디바이스 스캔"
✅ After:  "🔍 Find Phones"
```

**Guidelines**:
- Use emoji for visual recognition
- Start with action verb
- Keep under 4 words
- Add context in parentheses if needed

---

### Template #2: Tooltips

**Pattern**: [What it does] + [How long it takes] + [Optional tip]

#### Examples:

```
Button: "🌐 Set Up VPN"
Tooltip: "Sets up secure connections on all selected phones.
         Takes about 30 seconds per phone."

Button: "📱 Match Screen Sizes"
Tooltip: "Makes all phones use the same screen size and text size.
         Helps automation work better. Takes 1 minute."

Button: "🔄 Reset YouTube App"
Tooltip: "Clears YouTube cache and settings (keeps your login).
         Fixes most app issues. Takes 10 seconds."

Button: "🔧 Fix Now"
Tooltip: "Automatically fixes login problems on selected phones.
         Usually takes 2-3 minutes per phone."
```

**Guidelines**:
- First sentence: what it does
- Second sentence: how long
- Optional third: why or bonus tip
- Keep under 3 sentences

---

### Template #3: Status Messages

**Pattern**: [Icon] + [Current Action] + [Progress Indicator]

#### Examples:

```
✅ "✓ Connected to 12 of 16 phones"
⚠️ "Working on phone #3 of 12..."
✓ "Done! All phones are ready"
⏳ "Setting up VPN... 60% complete"
🔧 "Fixing login issue on phone #5"
📱 "Installing YouTube on 3 phones..."
```

**Guidelines**:
- Always include progress (x of y, percentage)
- Use present continuous tense ("working", "setting up")
- Keep under 10 words
- Add checkmark when done

---

### Template #4: Confirmation Dialogs

**Pattern**: [Action Summary] + [Impact Warning] + [Choice]

#### Examples:

```
🗑️ Reset All YouTube Apps?

This will:
• Log out all accounts
• Clear all settings
• Remove watch history

You'll need to log in again on each phone.

Are you sure?

[Yes, Reset Everything] [No, Cancel]
```

```
🔄 Restart All Phones?

This will:
• Close all apps
• Restart 12 phones
• Take about 2 minutes

Current work will be saved automatically.

Ready to restart?

[Yes, Restart] [No, Not Yet]
```

**Guidelines**:
- Start with clear action summary
- Use bullet points for impacts
- Explain what happens next
- Button text confirms the action
- Cancel option is always available

---

### Template #5: Success Messages

**Pattern**: [Celebration] + [Summary] + [Optional Next Step]

#### Examples:

```
✅ Great! All 12 Phones Connected

Everything's ready to go.

[Start Working] [View Details] [Close]
```

```
🎉 VPN Setup Complete!

Successfully set up secure connections on all phones.

[Continue to Login] [View Report] [Close]
```

```
✓ Done! YouTube Reset on 3 Phones

The app is now working properly.

[Test Login] [Close]
```

**Guidelines**:
- Start with positive emoji
- Summarize what succeeded
- Offer logical next action
- Keep celebratory but professional

---

### Template #6: Progress Indicators

**Pattern**: [Device] + [Progress Bar] + [Current Step]

#### Examples:

```
Phone #1  ████████████████████ 100% - Done ✓
Phone #2  ████████████░░░░░░░░ 60%  - Setting up VPN...
Phone #3  ████░░░░░░░░░░░░░░░░ 20%  - Installing YouTube
Phone #4  ░░░░░░░░░░░░░░░░░░░░ 0%   - Waiting...
```

**Guidelines**:
- Show all devices at once
- Use visual progress bar
- Include percentage
- Show current action in plain English
- Add checkmark when complete

---

### Template #7: Empty States

**Pattern**: [Icon] + [What's Missing] + [How to Add It]

#### Examples:

```
📱 No Phones Connected Yet

Connect your phones via USB to get started.

Need help? [Show Me How]
```

```
👤 No Accounts Added

Add Google accounts to use for YouTube login.

[Add Account] [Import from File]
```

```
📋 No Tasks Running

Select phones and click a button to start working.

[View Quick Start Guide]
```

**Guidelines**:
- Friendly icon
- Explain what's missing (not what's wrong)
- Show how to fix it
- Optional help link

---

### Template #8: Loading States

**Pattern**: [What's Happening] + [Optional Time Estimate]

#### Examples:

```
🔍 Finding phones... (usually takes 5 seconds)
⏳ Setting up VPN... (30 seconds per phone)
📥 Downloading YouTube... (about 1 minute)
🔄 Restarting phone... (this might take 2 minutes)
```

**Guidelines**:
- Present continuous tense ("-ing")
- Include time estimate when possible
- Use friendly emoji
- Never just say "Loading..."

---

## Tone Examples by Scenario

### Scenario 1: First Time User

**Before**:
```
Welcome to PhoneBoard Control Panel
Configure ADB path and device settings to begin
```

**After**:
```
👋 Welcome to PhoneBoard!

Let's get you set up. This will take about 5 minutes.

I'll help you:
• Install the phone connection tool
• Find your phones
• Set up your accounts

Ready to start?

[Let's Go!] [I Need Help] [I'll Do It Later]
```

**Tone**: Encouraging, patient, clear expectations

---

### Scenario 2: Task Completed Successfully

**Before**:
```
Operation completed successfully
[OK]
```

**After**:
```
✅ All Done!

Successfully set up 12 phones with VPN and YouTube.
Everything is working great.

Want to test it out?

[Run Test] [View Details] [Close]
```

**Tone**: Celebratory, confident, forward-looking

---

### Scenario 3: Something Went Wrong

**Before**:
```
Error: Operation failed with exception 0x8007045D
[OK]
```

**After**:
```
😕 Hmm, That Didn't Work

I tried to set up the VPN but ran into a problem.

The most common fix is to restart the phone
and try again.

[Restart Phone & Retry] [Try Different Method] [Get Help]
```

**Tone**: Empathetic, solution-focused, not alarming

---

### Scenario 4: Waiting for User Action

**Before**:
```
Manual intervention required
Approve USB debugging prompt on device
```

**After**:
```
👆 Your Turn!

Look at phone #3's screen. It's asking if you trust this computer.

Tap "OK" or "Always Allow" on the phone.

I'll wait here until you're done.

[I Did It] [Show Me What to Look For] [Skip This Phone]
```

**Tone**: Patient, guiding, supportive

---

### Scenario 5: Warning About Consequences

**Before**:
```
Warning: This operation will delete all data
Proceed? [Yes] [No]
```

**After**:
```
⚠️ Hold On!

Resetting the YouTube app will:
• Log you out of the current account
• Delete all settings and preferences
• Remove watch history

But don't worry - you can log back in right after.

Still want to reset?

[Yes, Reset It] [No, Cancel]
```

**Tone**: Cautious but not scary, transparent about impact

---

### Scenario 6: System Limitation

**Before**:
```
Maximum device limit reached (16/16)
```

**After**:
```
📱 That's All the Phones!

You've reached the maximum of 16 phones.

To add more phones, you'll need to disconnect some
or upgrade your setup.

[Manage Connected Phones] [Learn About Upgrading] [Close]
```

**Tone**: Informative, not apologetic, shows path forward

---

### Scenario 7: Setup Recommendation

**Before**:
```
Level 2 (UI Automator) recommended for optimal performance
```

**After**:
```
💡 Quick Tip

"Smart Auto" mode works best for most people.
It automatically finds buttons even if your screen
looks different.

The other modes are faster but can fail if YouTube
updates its design.

[Use Smart Auto (Recommended)] [I'll Choose Myself]
```

**Tone**: Helpful, educational, respects user choice

---

### Scenario 8: Long Process Starting

**Before**:
```
Starting batch operation on 16 devices
Estimated time: 480 seconds
```

**After**:
```
⏳ This Will Take About 8 Minutes

I'll work on all 16 phones one at a time.

Feel free to grab a coffee - I'll let you know when
I'm done. You can also check progress anytime.

[Start] [Watch Progress] [Cancel]
```

**Tone**: Transparent about time, permits multitasking

---

## Writing Checklist

Use this checklist for every new piece of copy:

### Clarity Checklist
- [ ] Would a 13-year-old understand this?
- [ ] No jargon without explanation
- [ ] Active voice (not passive)
- [ ] Specific numbers instead of "some" or "many"
- [ ] No acronyms unless explained first

### Tone Checklist
- [ ] Sounds like talking to a friend
- [ ] No negative framing ("don't", "can't" without solution)
- [ ] No blame language ("you failed to...")
- [ ] Encouraging without being fake
- [ ] Confident without being arrogant

### Action Checklist
- [ ] Clear what happens next
- [ ] Button text matches the action
- [ ] User has a way out (Cancel, Back, Skip)
- [ ] Success state is clear
- [ ] Error states include solutions

### Accessibility Checklist
- [ ] Icons have text labels
- [ ] Colors aren't the only indicator
- [ ] Important info isn't just in tooltips
- [ ] Error messages explain what went wrong
- [ ] Time estimates provided for long operations

---

## Implementation Priority

### Phase 1: Quick Wins (1-2 days)
1. Add tooltips to all buttons
2. Rewrite 10 most common error messages
3. Update button labels with emojis

### Phase 2: Core Experience (1 week)
4. Replace all technical terms in UI
5. Rewrite all status messages
6. Add friendly empty states

### Phase 3: Polish (2 weeks)
7. Create first-run tutorial with new voice
8. Update all confirmation dialogs
9. Write contextual help text

---

## Success Metrics

How to measure if the new voice is working:

### Qualitative
- Users complete tasks without asking "what does this mean?"
- Error messages lead to successful resolution
- Users feel confident, not intimidated

### Quantitative
- Reduction in support tickets about "what is X?"
- Increase in task completion rate
- Decrease in time to complete first setup

---

## Reference: Voice Comparison Table

| Situation | Old Voice | New Voice |
|-----------|-----------|-----------|
| **Greeting** | "PhoneBoard Control Panel" | "Welcome to PhoneBoard!" |
| **Success** | "Operation successful" | "Great! All done." |
| **Error** | "Error 403" | "Hmm, couldn't connect" |
| **Action** | "Execute command" | "Start working" |
| **Wait** | "Processing..." | "Working on it... (30 sec)" |
| **Warning** | "Warning: destructive operation" | "Hold on! This will delete things" |
| **Help** | "See documentation" | "Show me how" |
| **Progress** | "60% complete" | "Phone #3 of 5... almost there!" |

---

## Quick Reference Card

Post this near your desk:

```
┌─────────────────────────────────────────────┐
│     PHONEBOARD BRAND VOICE CHEAT SHEET      │
├─────────────────────────────────────────────┤
│                                             │
│ ✓ DO:                                       │
│   • Talk like texting a friend              │
│   • Use emoji for visual cues               │
│   • Explain technical terms simply          │
│   • Include time estimates                  │
│   • Celebrate small wins                    │
│   • Always show next steps                  │
│                                             │
│ ✗ DON'T:                                    │
│   • Use acronyms without explanation        │
│   • Blame users for errors                  │
│   • Say "error" without saying why          │
│   • Write walls of text                     │
│   • Use passive voice                       │
│   • Leave users stuck                       │
│                                             │
│ QUICK TEST:                                 │
│ "Would my mom understand this?"             │
│ If no → rewrite simpler                     │
│                                             │
└─────────────────────────────────────────────┘
```

---

## Appendix: Reading Level Testing

All copy should test at 8th grade or below. Use these tools:

1. **Hemingway Editor** (hemingwayapp.com)
   - Highlights complex sentences
   - Shows grade level
   - Free online tool

2. **Readable.com**
   - Multiple readability scores
   - Suggests simpler alternatives

3. **Microsoft Word**
   - Built-in Flesch-Kincaid grade level
   - Review tab → Readability Statistics

**Target Scores**:
- Flesch Reading Ease: 60-70 (Plain English)
- Flesch-Kincaid Grade: 8.0 or below
- Gunning Fog: 8-10

---

## Final Notes

### Remember

This isn't about dumbing down - it's about **opening up**.

Technical users will still understand "Set Up VPN" even if we
don't call it "NekoBox deployment via UI Automator protocol".

But non-technical users will finally feel welcome.

### Brand Promise

**"PhoneBoard makes multi-device automation as easy as texting a friend."**

Every word we write should support that promise.

---

**Version**: 1.0
**Last Updated**: 2025-11-03
**Owner**: Brand & UX Team
**Status**: Ready for Implementation