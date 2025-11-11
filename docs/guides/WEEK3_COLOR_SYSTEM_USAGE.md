# Week 3 Color System - User Guide

**PhoneBoard GUI 색상 시스템 사용 가이드**

---

## 개요

PhoneBoard GUI는 Bootstrap에서 영감을 받은 일관된 색상 시스템을 사용합니다. 모든 색상은 중앙 집중식으로 관리되어 일관성 있고 접근성 높은 사용자 경험을 제공합니다.

---

## 색상 의미

### 상태 색상 (Status Colors)

| 색상 | 의미 | 사용 예시 |
|------|------|-----------|
| 🟢 **초록색** (success) | 성공, 정상 작동 | 디바이스 연결됨, 작업 완료 |
| 🔴 **빨간색** (error/danger) | 오류, 실패 | 디바이스 연결 끊김, 작업 실패 |
| 🟡 **노란색** (warning) | 경고, 주의 필요 | 작업 일시정지, 설정 변경 |
| 🔵 **파란색** (info/primary) | 정보, 기본 작업 | 작업 진행 중, 일반 버튼 |
| ⚫ **회색** (secondary) | 보조 작업, 비활성 | 부가 기능, 비활성화된 상태 |
| 🔷 **청록색** (info) | 추가 정보 | 설정 버튼, 검색 |

---

## 패널별 색상 가이드

### 1. 디바이스 패널 (Device Panel)

**버튼 색상**:
- **🟢 복구 시작** - 초록색 (성공 작업 시작)
- **🟡 일시정지** - 노란색 (주의가 필요한 작업)
- **🔵 재시작** - 파란색 (일반 작업)
- **⚫ YouTube 초기화** - 회색 (보조 작업)
- **🔷 화면 크기 통일** - 청록색 (설정 작업)
- **🔵 인터넷 설정** - 파란색 (기본 작업)

**디바이스 상태 색상**:
- 초록색: 연결됨, 정상 작동
- 노란색: 작업 진행 중, 복구 중
- 빨간색: 오류 발생, 연결 끊김
- 파란색: 대기 중

### 2. 로그 패널 (Logs Panel)

**로그 레벨 색상**:
- 🔍 **DEBUG** (회색) - 디버깅 정보
- ℹ️ **INFO** (파란색) - 일반 정보
- ✅ **SUCCESS** (초록색) - 성공 메시지
- ⚠️ **WARNING** (노란색) - 경고 메시지
- ❌ **ERROR** (빨간색, 굵게) - 오류 메시지
- 🚨 **CRITICAL** (빨간 배경, 굵게) - 긴급 메시지

**버튼 색상**:
- **🔵 새로고침** - 파란색 (기본 작업)
- **🟢 로그 저장** - 초록색 (성공/저장 작업)
- **🔴 전체 삭제** - 빨간색 (위험한 작업)
- **🔷 검색** - 청록색 (정보 작업)

### 3. 복구 패널 (Recovery Panel)

**복구 레벨 설명 색상**:
- 방법 1 (회색) - 미구현 상태
- 방법 2 (파란색) - 권장 방식
- 방법 3 (노란색) - 실험적 방식
- 방법 4 (초록색) - 100% 성공 보장
- 방법 5 (빨간색) - 긴급 모드

**버튼 색상**:
- **🟢 복구 시작** - 초록색 (성공 작업)
- **🔴 중지** - 빨간색 (위험한 작업)
- **⚫ YouTube만 초기화** - 회색 (보조 작업)
- **🔵 인터넷 우회 IP 변경** - 파란색 (기본 작업)

**진행률 바 색상**:
- 파란색 (working) - 작업 진행 중

### 4. 설정 패널 (Settings Panel)

**버튼 색상**:
- **🟢 저장** - 초록색 (성공/저장 작업)
- **🟡 기본값으로 복원** - 노란색 (주의 필요)
- **🔵 적용** - 파란색 (기본 작업)

---

## 사용자 경험 개선사항

### 시각적 계층 구조

색상을 통해 버튼의 중요도와 위험도를 한눈에 파악할 수 있습니다:

1. **초록색** - "해도 안전한" 긍정적 작업
2. **파란색** - "일반적인" 기본 작업
3. **노란색** - "주의가 필요한" 작업
4. **빨간색** - "신중해야 하는" 위험한 작업

### 호버 효과 (Hover Effects)

모든 컬러 버튼은 마우스를 올리면 더 어두운 색상으로 변경되어 클릭 가능함을 명확히 표시합니다.

### 접근성 (Accessibility)

모든 색상 조합은 WCAG AA 기준을 충족합니다:
- 최소 4.5:1 명암비 보장
- 색맹 사용자도 이모지로 구분 가능
- 고대비 모드에서도 명확한 텍스트

---

## 개발자를 위한 가이드

### 새 버튼 추가하기

```python
from gui.components.colored_widgets import ColoredButton

# 성공 작업 버튼 (초록색)
start_btn = ColoredButton(
    parent,
    text="▶️ 시작",
    command=self.start_task,
    button_type="success",  # 초록색
    width=15
)

# 위험 작업 버튼 (빨간색)
delete_btn = ColoredButton(
    parent,
    text="🗑️ 삭제",
    command=self.delete_data,
    button_type="danger",  # 빨간색
    width=15
)

# 일반 작업 버튼 (파란색)
refresh_btn = ColoredButton(
    parent,
    text="🔄 새로고침",
    command=self.refresh,
    button_type="primary",  # 파란색
    width=15
)
```

### 로그 메시지 색상 적용

```python
from gui.components.colored_widgets import LogText

# LogText 위젯 생성
log_widget = LogText(parent, height=20, width=80)

# 색상이 자동으로 적용되는 로그 추가
log_widget.add_log("INFO", "시스템 시작됨")        # 파란색
log_widget.add_log("SUCCESS", "작업 완료")         # 초록색
log_widget.add_log("WARNING", "경고 발생")         # 노란색
log_widget.add_log("ERROR", "오류 발생")           # 빨간색
log_widget.add_log("CRITICAL", "긴급 상황")        # 빨간 배경
```

### 진행률 바 색상 변경

```python
from gui.components.colored_widgets import create_progress_bar

# 작업 진행 중 (파란색)
progress = create_progress_bar(parent, status="working", length=400)

# 성공 (초록색)
progress_success = create_progress_bar(parent, status="success", length=400)

# 오류 (빨간색)
progress_error = create_progress_bar(parent, status="error", length=400)
```

### 색상 상수 사용

```python
from gui.constants import STATUS_COLORS, TEXT_COLORS, BG_COLORS

# 레이블 색상 변경
label.config(foreground=TEXT_COLORS["success"])  # 초록색 텍스트

# 배경색 변경
frame.config(bg=BG_COLORS["panel"])  # 회색 배경

# 상태 색상 사용
status_indicator.config(bg=STATUS_COLORS["warning"])  # 노란색 배경
```

---

## 색상 코드 참조

### Bootstrap 기반 색상 팔레트

| 색상 이름 | Hex 코드 | RGB | 용도 |
|-----------|----------|-----|------|
| **Primary (파란색)** | #007bff | rgb(0, 123, 255) | 기본 작업 버튼 |
| **Secondary (회색)** | #6c757d | rgb(108, 117, 125) | 보조 작업 버튼 |
| **Success (초록색)** | #28a745 | rgb(40, 167, 69) | 성공/저장 버튼 |
| **Danger (빨간색)** | #dc3545 | rgb(220, 53, 69) | 위험/삭제 버튼 |
| **Warning (노란색)** | #ffc107 | rgb(255, 193, 7) | 경고/주의 버튼 |
| **Info (청록색)** | #17a2b8 | rgb(23, 162, 184) | 정보/설정 버튼 |

### 텍스트 색상

| 색상 이름 | Hex 코드 | 용도 |
|-----------|----------|------|
| **Primary Text** | #212529 | 주요 텍스트 (거의 검정) |
| **Secondary Text** | #6c757d | 부가 텍스트 (회색) |
| **Success Text** | #155724 | 성공 메시지 (진한 초록) |
| **Error Text** | #721c24 | 오류 메시지 (진한 빨강) |
| **Warning Text** | #856404 | 경고 메시지 (진한 노랑) |
| **Info Text** | #004085 | 정보 메시지 (진한 파랑) |

---

## FAQ

### Q1: 버튼 색상을 임시로 변경하고 싶어요

A: `ColoredButton`은 일반 `tk.Button`을 상속하므로 동일하게 설정 가능합니다:
```python
btn = ColoredButton(parent, text="Test", button_type="success")
btn.config(bg="#ff0000")  # 빨간색으로 임시 변경
```

### Q2: 다크 모드를 지원하나요?

A: 현재는 라이트 모드만 지원합니다. 다크 모드는 Week 3 Day 3-4에 추가될 예정입니다.

### Q3: 커스텀 색상을 추가하고 싶어요

A: `gui/constants.py`의 `BUTTON_COLORS`에 새 색상을 추가하세요:
```python
BUTTON_COLORS = {
    "custom": {
        "bg": "#your_color",
        "fg": "#ffffff",
        "hover": "#darker_shade",
        "active": "#even_darker"
    }
}
```

### Q4: 로그 레벨을 새로 추가하고 싶어요

A: `gui/constants.py`의 `LOG_STYLES`에 추가:
```python
LOG_STYLES = {
    "CUSTOM": {
        "emoji": "🔥",
        "color": "#your_color",
        "weight": "bold"
    }
}
```

---

## 문제 해결

### 색상이 표시되지 않아요

1. **캐시 삭제**: `__pycache__` 폴더 삭제 후 재실행
2. **import 확인**: 파일 상단에 올바른 import가 있는지 확인
3. **Tkinter 버전**: Python 3.8+ 권장

### 버튼 호버 효과가 작동하지 않아요

- Windows: Tkinter의 기본 동작입니다 (정상)
- macOS/Linux: 정상 작동해야 합니다
- 해결방법: `ColoredButton` 클래스가 `<Enter>`, `<Leave>` 이벤트를 자동 바인딩하므로 추가 설정 불필요

### 명암비가 낮아 보여요

- 모든 색상은 WCAG AA 검증을 거쳤습니다 (4.5:1 이상)
- 모니터 밝기나 색온도를 조정해보세요
- 고대비 모드가 필요하면 요청해주세요

---

**문서 작성**: 2025-11-04
**버전**: Week 3 Day 1-2 Complete
**다음 업데이트**: Week 3 Day 3-4 (다크 모드 추가)
