# Quick Start: YouTube Login GUI

**5-Minute Setup Guide**

---

## Step 1: Launch GUI

```bash
cd phoneboard
python run_gui.py
```

## Step 2: Open YouTube Login Tab

Click the **"🔐 YouTube Login"** tab in the main window.

## Step 3: Add Your Google Account

1. Click **"Add Account"** button
2. Fill in the form:
   ```
   Email: your-email@gmail.com
   Password: your-password
   Device: Select from dropdown
   Notes: (optional) "Test account for device 3039"
   ```
3. Click **"Save"**

## Step 4: Assign to Device

1. Select the account in the list
2. Select device from dropdown menu
3. Click **"Assign to Device"**
4. Confirmation appears in status area

## Step 5: Start Login

1. Check the device(s) you want to login
2. Click **"Start Login"**
3. Watch the progress:
   ```
   Step 1/5: Navigate to www.google.com (0%)
   Step 2/5: Click Sign In button (20%)
   Step 3/5: Enter email (40%)
   Step 4/5: Enter password (60%)
   Step 5/5: Verify login (80%)
   Completed! (100%)
   ```

## Step 6: Verify Success

- Status shows **"Success"** in green
- Last login timestamp updated
- Device ready for YouTube automation!

---

## Troubleshooting

### Login Failed?

1. **Check screenshot** in `screenshots/debug/`
2. **View logs** in Logs tab
3. **Click "Retry Failed"** to try again

### Device Not Responding?

1. Verify ADB connection: `adb devices`
2. Check device screen is on
3. Ensure browser is installed

### Can't Find Account?

1. Check `config/google_accounts.json`
2. Verify JSON syntax is correct
3. Reload GUI to refresh

---

## Configuration File

Edit `config/google_accounts.json` for advanced settings:

```json
{
  "settings": {
    "max_retry_attempts": 3,
    "retry_delay_seconds": 5,
    "screenshot_on_error": true,
    "login_flow": "natural",
    "entry_point": "www.google.com"
  }
}
```

---

## Next Steps

After successful login:

1. Navigate to Device tab
2. Select devices with logged-in accounts
3. Start YouTube automation tasks
4. Monitor progress in real-time

---

## Help & Support

- **Full Documentation**: `YOUTUBE_LOGIN_GUI_INTEGRATION_COMPLETE.md`
- **Test Suite**: `python test_youtube_login_simple.py`
- **Logs Location**: GUI Logs Panel
- **Screenshots**: `screenshots/debug/`

---

**Questions?** Check the main documentation for detailed explanations.

*Last Updated: 2025-11-03*
