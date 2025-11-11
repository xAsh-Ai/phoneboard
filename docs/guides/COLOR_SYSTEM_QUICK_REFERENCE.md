# Color System Quick Reference Card

**PhoneBoard GUI - Week 3 Color System**

---

## 🎨 Button Types

| Type | Color | When to Use | Example |
|------|-------|-------------|---------|
| **success** | 🟢 Green | Positive actions | 복구 시작, 저장 |
| **danger** | 🔴 Red | Destructive actions | 중지, 전체 삭제 |
| **warning** | 🟡 Yellow | Caution needed | 일시정지, 기본값으로 복원 |
| **primary** | 🔵 Blue | Default actions | 재시작, 새로고침, 적용 |
| **secondary** | ⚫ Gray | Secondary actions | YouTube 초기화 |
| **info** | 🔷 Teal | Info/settings | 검색, 화면 크기 통일 |

---

## 📝 Quick Code Templates

### Create a Button
```python
from gui.components.colored_widgets import ColoredButton

btn = ColoredButton(
    parent,
    text="버튼 텍스트",
    command=callback_function,
    button_type="success",  # Choose from above
    width=15
)
```

### Add Colored Log
```python
from gui.components.colored_widgets import LogText

log = LogText(parent, height=20)
log.add_log("INFO", "정보 메시지")      # Blue
log.add_log("SUCCESS", "성공!")       # Green
log.add_log("WARNING", "주의 필요")    # Yellow
log.add_log("ERROR", "오류 발생")      # Red
```

### Create Progress Bar
```python
from gui.components.colored_widgets import create_progress_bar

progress = create_progress_bar(
    parent,
    status="working",  # working/success/error
    length=400
)
progress['value'] = 50  # Set progress
```

---

## 🎯 Color Constants

```python
from gui.constants import STATUS_COLORS, TEXT_COLORS, BG_COLORS

# Status colors
STATUS_COLORS["success"]  # #28a745 (green)
STATUS_COLORS["error"]    # #dc3545 (red)
STATUS_COLORS["warning"]  # #ffc107 (yellow)
STATUS_COLORS["info"]     # #007bff (blue)

# Text colors
TEXT_COLORS["primary"]    # #212529 (dark gray)
TEXT_COLORS["success"]    # #155724 (dark green)
TEXT_COLORS["error"]      # #721c24 (dark red)
TEXT_COLORS["warning"]    # #856404 (dark yellow)

# Background colors
BG_COLORS["default"]      # #ffffff (white)
BG_COLORS["panel"]        # #f8f9fa (light gray)
BG_COLORS["selected"]     # #cfe2ff (light blue)
```

---

## ✅ Pre-Flight Checklist

Before adding new UI elements:

- [ ] Use `ColoredButton` instead of `ttk.Button`
- [ ] Choose semantic `button_type` (not hardcoded colors)
- [ ] Use `TEXT_COLORS` for labels (not "red", "blue")
- [ ] Use `create_progress_bar` for progress bars
- [ ] Use `LogText` for log displays

---

## 🚫 Common Mistakes

**❌ DON'T:**
```python
btn = ttk.Button(parent, text="Start")  # Old style
label.config(foreground="red")          # Hardcoded color
```

**✅ DO:**
```python
btn = ColoredButton(parent, text="Start", button_type="success")
label.config(foreground=TEXT_COLORS["error"])
```

---

## 📚 Full Documentation

- **User Guide**: [WEEK3_COLOR_SYSTEM_USAGE.md](WEEK3_COLOR_SYSTEM_USAGE.md)
- **Completion Report**: [../reports/WEEK3_DAY1-2_COLOR_SYSTEM_COMPLETE.md](../reports/WEEK3_DAY1-2_COLOR_SYSTEM_COMPLETE.md)

---

**Last Updated**: 2025-11-04
**Status**: Week 3 Day 1-2 Complete ✅
