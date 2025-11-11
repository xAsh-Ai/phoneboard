# Debug Screenshots Index

## 📁 Folder Purpose
Debug screenshots captured during PhoneBoard development and troubleshooting. These images document UI states, errors, and verification results.

## 📸 Screenshot Categories

### Browser & Network Testing
- browser_test.png, browser_test2.png, browser_iptest.png, browser_test_final.png
- **Purpose**: Browser-based proxy and network connectivity tests
- **Usage**: Verify VPN/proxy configuration working

### Proxy Testing
- proxy_type_menu.png, http_proxy_test.png, proxy4_test.png
- proxy_test_1.png, proxy_test_status.png, proxy_test_status2.png
- **Purpose**: Different proxy types and connection status verification
- **Usage**: Debugging proxy configuration issues

### NekoBox UI States
- nekobox_status.png, nekobox_screen.png, nekobox_debug.png
- **Purpose**: NekoBox app interface states during automation
- **Usage**: Element detection, UI debugging, automation verification

### Device Setup
- 폰보드_와이파이1.png, 폰보드_와이파이2.png (WiFi setup screens)
- **Purpose**: WiFi configuration on Android devices
- **Usage**: Device setup troubleshooting

### Test Results
- test_result.png, final_test.png, browser_test_fixed.png
- **Purpose**: Final verification and test completion screenshots
- **Usage**: Validation of successful configurations

### App Installation
- playstore_youtube.png
- **Purpose**: YouTube app installation via Play Store
- **Usage**: APK installation troubleshooting

## 📝 Screenshot Guidelines

**When adding debug screenshots:**
1. Use descriptive filenames: `{component}_{state}_{device_id}.png`
2. Include date in filename for version tracking: `{component}_{date}.png`
3. Annotate critical screenshots with arrows/text before saving
4. Reference in issue reports or documentation
5. Update this INDEX.md with new screenshot purpose

**Naming Conventions:**
- Test results: `{test_name}_result_{device}.png`
- UI states: `{app}_{screen}_{timestamp}.png`
- Errors: `error_{component}_{date}.png`
- Network: `{protocol}_test_{status}.png`

## 🔍 Finding Screenshots

**By Component:**
- NekoBox: nekobox_*.png
- Browser tests: browser_*.png
- Proxy: proxy_*.png
- WiFi: 폰보드_와이파이*.png

**By Purpose:**
- Verification: *_test_*.png, *_status*.png, test_result.png
- Debugging: nekobox_debug.png, browser_test*.png
- Installation: playstore_*.png

## ⚠️ Important Notes

- Screenshots contain sensitive information (IP addresses, device IDs)
- Do NOT commit screenshots with credentials visible
- Clean up old screenshots periodically (keep last 3 months)
- Reference screenshots in documentation with relative paths

## 🧹 Cleanup Policy

**Keep screenshots if:**
- Referenced in active documentation
- Document unique issues
- Show successful configurations
- Less than 3 months old

**Delete screenshots if:**
- Duplicates with no additional context
- Older than 6 months with no references
- No clear purpose or labeling
- Issue resolved and documented elsewhere
