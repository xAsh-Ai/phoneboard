# NekoBox Complete UI Blueprint
## Auto-generated LLM Automation Guide

### Device Information
- Device ID: 988919484344525849
- Resolution: None
- Package: moe.nb4a
- Main Activity: io.nekohasekai.sagernet.ui.MainActivity

---

## Screen Map

### Main Screen

**Elements:**
- Total UI elements: 40
- Clickable elements: 10

**Profile Cards:**
```json
[
  {
    "profile_name": "127.0.0.1:1080",
    "name_coords": {
      "x": 270,
      "y": 391
    },
    "edit_icon": {
      "coords": {
        "x": 632,
        "y": 392
      },
      "bounds": "[548,308][716,476]"
    },
    "share_icon": {
      "coords": {
        "x": 800,
        "y": 392
      },
      "bounds": "[716,308][884,476]"
    },
    "delete_icon": {
      "coords": {
        "x": 968,
        "y": 392
      },
      "bounds": "[884,308][1052,476]"
    }
  }
]
```

**Toolbar:**
```json
[
  {
    "resource_id": "moe.nb4a:id/action_bar_root",
    "content_desc": "",
    "text": "",
    "center": {
      "x": 540,
      "y": 918
    },
    "clickable": false,
    "class": "android.widget.FrameLayout"
  },
  {
    "resource_id": "moe.nb4a:id/toolbar",
    "content_desc": "",
    "text": "",
    "center": {
      "x": 540,
      "y": 182
    },
    "clickable": true,
    "class": "android.view.ViewGroup"
  },
  {
    "resource_id": "moe.nb4a:id/action_search",
    "content_desc": "",
    "text": "",
    "center": {
      "x": 688,
      "y": 182
    },
    "clickable": false,
    "class": "androidx.appcompat.widget.LinearLayoutCompat"
  },
  {
    "resource_id": "moe.nb4a:id/action_misc",
    "content_desc": "",
    "text": "",
    "center": {
      "x": 856,
      "y": 182
    },
    "clickable": true,
    "class": "android.widget.Button"
  }
]
```

**FAB (Floating Action Button):**
```json
{
  "content_desc": "\u8fde\u63a5",
  "coords": {
    "x": 540,
    "y": 1598
  },
  "bounds": "[442,1500][638,1696]",
  "clickable": true
}
```

---

### Profile Edit Screen

**Access:** Click edit icon on profile card (resource-id: moe.nb4a:id/edit)

**Fields:** (6 total)

#### 配置名称
- Current value: `未设置`
- Tap coordinates: `{'x': 540, 'y': 414}`
- Clickable bounds: `[0,280][1080,548]`

#### 服务器设置
- Current value: `None`
- Tap coordinates: `None`
- Clickable bounds: `None`

#### 版本
- Current value: `SOCKS4A`
- Tap coordinates: `{'x': 540, 'y': 867}`
- Clickable bounds: `[0,733][1080,1001]`

#### 服务器
- Current value: `127.0.0.1`
- Tap coordinates: `{'x': 540, 'y': 1135}`
- Clickable bounds: `[0,1001][1080,1269]`

#### 服务器端口
- Current value: `1080`
- Tap coordinates: `{'x': 540, 'y': 1403}`
- Clickable bounds: `[0,1269][1080,1537]`

#### 用户名 (可选)
- Current value: `未设置`
- Tap coordinates: `{'x': 540, 'y': 1644}`
- Clickable bounds: `[0,1537][1080,1752]`

---

### Text Input Mechanisms

---

## Navigation Patterns

### Opening Edit Screen
```python
# Method 1: Click edit icon
tap(edit_icon_coords_x, edit_icon_coords_y)

# Method 2: Long press profile card
long_press(profile_card_coords_x, profile_card_coords_y, duration=1500)
```

### Opening Field Dialog
```python
# Click on field container
tap(field_tap_coords_x, field_tap_coords_y)
wait(1000)  # Wait for dialog animation
```

### Text Input Workflow
```python
# CORRECT METHOD:
1. Click field → Opens dialog
2. Click EditText center → Focus
3. Select all text: KEYCODE_A + CTRL
4. Type new value: input text "value"
5. Click OK button
6. Verify in UI dump

# INCORRECT: Direct input text appends instead of replacing
```

### Saving Changes
```python
# Click Apply button (right side of toolbar)
tap(apply_button_coords_x, apply_button_coords_y)
wait(1000)  # Wait for save operation
```

---

## Common Pitfalls

### ❌ Text Input Fails
**Problem:** `adb shell input text` appends to existing text

**Solution:**
```python
# Method 1: Select all first
shell("input keyevent KEYCODE_MOVE_HOME")
shell("input keyevent --longpress KEYCODE_SHIFT_LEFT")
shell("input keyevent KEYCODE_MOVE_END")
shell("input text 'new_value'")

# Method 2: Use uiautomator2
import uiautomator2 as u2
d = u2.connect(DEVICE_ID)
d(resourceId="android:id/edit").set_text("new_value")
```

### ❌ Changes Not Saved
**Problem:** Forgot to click Apply button

**Solution:** Always click toolbar Apply button (resource-id: moe.nb4a:id/action_apply)

### ❌ Dialog Not Opening
**Problem:** Clicking wrong coordinates

**Solution:** Use the `tap_coords` from field data, not `title_coords`

---

## Full Automation Example

```python
def configure_socks5_profile(server, port, username, password):
    # 1. Launch app
    shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
    wait(2000)

    # 2. Click edit icon
    tap(edit_icon_x, edit_icon_y)
    wait(2000)

    # 3. Configure server
    tap(server_field_tap_x, server_field_tap_y)
    wait(1000)
    d(resourceId="android:id/edit").set_text(server)
    tap(ok_button_x, ok_button_y)
    wait(500)

    # 4. Configure port
    tap(port_field_tap_x, port_field_tap_y)
    wait(1000)
    d(resourceId="android:id/edit").set_text(str(port))
    tap(ok_button_x, ok_button_y)
    wait(500)

    # 5. Configure username
    scroll_down()  # Username may be below fold
    tap(username_field_tap_x, username_field_tap_y)
    wait(1000)
    d(resourceId="android:id/edit").set_text(username)
    tap(ok_button_x, ok_button_y)
    wait(500)

    # 6. Configure password
    tap(password_field_tap_x, password_field_tap_y)
    wait(1000)
    d(resourceId="android:id/edit").set_text(password)
    tap(ok_button_x, ok_button_y)
    wait(500)

    # 7. Save
    tap(apply_button_x, apply_button_y)
    wait(2000)

    # 8. Verify
    ui_dump = dump_ui()
    # Check profile name shows correct server:port
```

---

## UI Dump Files Reference

All UI dumps and screenshots are saved in `blueprint/` directory:

- edit_screen.png
- edit_screen.xml
- main_screen.png
- main_screen.xml

---

## JSON Blueprint Data

Complete machine-readable blueprint:

```json
{
  "device_id": "988919484344525849",
  "resolution": null,
  "screens": {
    "main": {
      "screenshot": "blueprint/main_screen.png",
      "ui_dump": "blueprint/main_screen.xml",
      "total_elements": 40,
      "clickable_elements": 10,
      "elements": {
        "toolbar": [
          {
            "resource_id": "moe.nb4a:id/action_bar_root",
            "content_desc": "",
            "text": "",
            "center": {
              "x": 540,
              "y": 918
            },
            "clickable": false,
            "class": "android.widget.FrameLayout"
          },
          {
            "resource_id": "moe.nb4a:id/toolbar",
            "content_desc": "",
            "text": "",
            "center": {
              "x": 540,
              "y": 182
            },
            "clickable": true,
            "class": "android.view.ViewGroup"
          },
          {
            "resource_id": "moe.nb4a:id/action_search",
            "content_desc": "",
            "text": "",
            "center": {
              "x": 688,
              "y": 182
            },
            "clickable": false,
            "class": "androidx.appcompat.widget.LinearLayoutCompat"
          },
          {
            "resource_id": "moe.nb4a:id/action_misc",
            "content_desc": "",
            "text": "",
            "center": {
              "x": 856,
              "y": 182
            },
            "clickable": true,
            "class": "android.widget.Button"
          }
        ],
        "profile_cards": [
          {
            "profile_name": "127.0.0.1:1080",
            "name_coords": {
              "x": 270,
              "y": 391
            },
            "edit_icon": {
              "coords": {
                "x": 632,
                "y": 392
              },
              "bounds": "[548,308][716,476]"
            },
            "share_icon": {
              "coords": {
                "x": 800,
                "y": 392
              },
              "bounds": "[716,308][884,476]"
            },
            "delete_icon": {
              "coords": {
                "x": 968,
                "y": 392
              },
              "bounds": "[884,308][1052,476]"
            }
          }
        ],
        "fab": {
          "content_desc": "连接",
          "coords": {
            "x": 540,
            "y": 1598
          },
          "bounds": "[442,1500][638,1696]",
          "clickable": true
        },
        "navigation": [
          {
            "resource_id": "moe.nb4a:id/drawer_layout",
            "content_desc": "",
            "coords": {
              "x": 540,
              "y": 918
            },
            "clickable": false
          }
        ]
      }
    },
    "edit": {
      "screenshot": "blueprint/edit_screen.png",
      "ui_dump": "blueprint/edit_screen.xml",
      "fields": [
        {
          "title": "配置名称",
          "title_coords": {
            "x": 370,
            "y": 377
          },
          "summary": "未设置",
          "summary_coords": {
            "x": 328,
            "y": 455
          },
          "clickable_bounds": "[0,280][1080,548]",
          "resource_id": null,
          "tap_coords": {
            "x": 540,
            "y": 414
          }
        },
        {
          "title": "服务器设置",
          "title_coords": {
            "x": 540,
            "y": 668
          },
          "summary": null,
          "summary_coords": null,
          "clickable_bounds": null,
          "resource_id": null
        },
        {
          "title": "版本",
          "title_coords": {
            "x": 311,
            "y": 830
          },
          "summary": "SOCKS4A",
          "summary_coords": {
            "x": 369,
            "y": 908
          },
          "clickable_bounds": "[0,733][1080,1001]",
          "resource_id": null,
          "tap_coords": {
            "x": 540,
            "y": 867
          }
        },
        {
          "title": "服务器",
          "title_coords": {
            "x": 340,
            "y": 1098
          },
          "summary": "127.0.0.1",
          "summary_coords": {
            "x": 363,
            "y": 1176
          },
          "clickable_bounds": "[0,1001][1080,1269]",
          "resource_id": null,
          "tap_coords": {
            "x": 540,
            "y": 1135
          }
        },
        {
          "title": "服务器端口",
          "title_coords": {
            "x": 399,
            "y": 1366
          },
          "summary": "1080",
          "summary_coords": {
            "x": 312,
            "y": 1444
          },
          "clickable_bounds": "[0,1269][1080,1537]",
          "resource_id": null,
          "tap_coords": {
            "x": 540,
            "y": 1403
          }
        },
        {
          "title": "用户名 (可选)",
          "title_coords": {
            "x": 428,
            "y": 1634
          },
          "summary": "未设置",
          "summary_coords": {
            "x": 328,
            "y": 1712
          },
          "clickable_bounds": "[0,1537][1080,1752]",
          "resource_id": null,
          "tap_coords": {
            "x": 540,
            "y": 1644
          }
        }
      ],
      "toolbar": [
        {
          "resource_id": "moe.nb4a:id/action_bar_root",
          "content_desc": "",
          "text": "",
          "center": {
            "x": 540,
            "y": 918
          },
          "clickable": false,
          "class": "android.widget.FrameLayout"
        },
        {
          "resource_id": "moe.nb4a:id/toolbar",
          "content_desc": "",
          "text": "",
          "center": {
            "x": 540,
            "y": 182
          },
          "clickable": false,
          "class": "android.view.ViewGroup"
        },
        {
          "resource_id": "moe.nb4a:id/action_apply",
          "content_desc": "应用",
          "text": "",
          "center": {
            "x": 856,
            "y": 182
          },
          "clickable": true,
          "class": "android.widget.Button"
        }
      ]
    }
  },
  "interactions": {},
  "text_input_mechanisms": {},
  "navigation_patterns": {}
}
```

---

*Generated by NekoBox Deep Mapper*
*For LLM automation purposes*
