"""
Settings Panel
시스템 설정 및 구성 관리
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict
from gui.constants import ACTION_EMOJIS
from gui.components.colored_widgets import ColoredButton


class SettingsPanel:
    """설정 패널"""

    def __init__(self, parent, controller):
        self.parent = parent
        self.controller = controller
        self.frame = ttk.Frame(parent)

        # 설정 값들
        self.settings = {}

        self._create_ui()
        self._load_settings()

    def _create_ui(self):
        """UI 생성"""
        # 스크롤 가능한 프레임
        canvas = tk.Canvas(self.frame)
        scrollbar = ttk.Scrollbar(self.frame, orient=tk.VERTICAL, command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 설정 섹션들
        self._create_recovery_settings(scrollable_frame)
        self._create_notification_settings(scrollable_frame)
        self._create_task_settings(scrollable_frame)
        self._create_network_settings(scrollable_frame)
        self._create_advanced_settings(scrollable_frame)
        self._create_accessibility_settings(scrollable_frame)
        self._create_animation_settings(scrollable_frame)

        # 하단: 저장/복원 버튼
        self._create_action_buttons()

    def _create_recovery_settings(self, parent):
        """복구 시스템 설정"""
        frame = ttk.LabelFrame(parent, text="복구 시스템 설정", padding=10)
        frame.pack(fill=tk.X, pady=5)

        # 자동 복구 활성화
        self.auto_recovery_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            frame,
            text="자동 복구 활성화",
            variable=self.auto_recovery_var
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=2)

        # 계정 차단 감지 시 즉시 복구
        self.immediate_recovery_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            frame,
            text="계정 차단 감지 시 즉시 복구",
            variable=self.immediate_recovery_var
        ).grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=2)

        # 복구 재시도 횟수
        ttk.Label(frame, text="복구 재시도 횟수:").grid(row=2, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.retry_count_var = tk.IntVar(value=3)
        retry_combo = ttk.Combobox(
            frame,
            textvariable=self.retry_count_var,
            values=[1, 2, 3, 5, 10],
            state="readonly",
            width=10
        )
        retry_combo.grid(row=2, column=1, sticky=tk.W, pady=5)

        # 복구 실패 시 동작
        ttk.Label(frame, text="복구 실패 시:").grid(row=3, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.recovery_fail_action_var = tk.StringVar(value="방법 4로 전환")
        fail_action_combo = ttk.Combobox(
            frame,
            textvariable=self.recovery_fail_action_var,
            values=["방법 4로 전환", "다음 방법 시도", "알림만 발송", "작업 중지"],
            state="readonly",
            width=20
        )
        fail_action_combo.grid(row=3, column=1, sticky=tk.W, pady=5)

        # YouTube 초기화 대기 시간
        ttk.Label(frame, text="YouTube 초기화 후 대기 시간 (초):").grid(row=4, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.youtube_reset_wait_var = tk.IntVar(value=5)
        ttk.Spinbox(
            frame,
            from_=3,
            to=30,
            textvariable=self.youtube_reset_wait_var,
            width=10
        ).grid(row=4, column=1, sticky=tk.W, pady=5)

    def _create_notification_settings(self, parent):
        """알림 설정"""
        frame = ttk.LabelFrame(parent, text="알림 설정", padding=10)
        frame.pack(fill=tk.X, pady=5)

        # 시스템 알림
        self.system_notification_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            frame,
            text="시스템 알림 사용",
            variable=self.system_notification_var
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=2)

        # 소리 알림
        self.sound_notification_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            frame,
            text="소리 알림 사용",
            variable=self.sound_notification_var
        ).grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=2)

        # Telegram 알림 (미구현)
        telegram_frame = ttk.Frame(frame)
        telegram_frame.grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=5)

        self.telegram_notification_var = tk.BooleanVar(value=False)
        telegram_check = ttk.Checkbutton(
            telegram_frame,
            text="Telegram 알림 사용",
            variable=self.telegram_notification_var,
            state=tk.DISABLED
        )
        telegram_check.pack(side=tk.LEFT)

        ttk.Label(
            telegram_frame,
            text="(준비 중)",
            foreground="gray"
        ).pack(side=tk.LEFT, padx=5)

        # Telegram API 키
        ttk.Label(frame, text="Telegram Bot Token:").grid(row=3, column=0, sticky=tk.W, pady=2, padx=(20, 10))
        self.telegram_token_var = tk.StringVar()
        telegram_entry = ttk.Entry(
            frame,
            textvariable=self.telegram_token_var,
            width=30,
            state=tk.DISABLED
        )
        telegram_entry.grid(row=3, column=1, sticky=tk.W, pady=2)

        ttk.Label(frame, text="Telegram Chat ID:").grid(row=4, column=0, sticky=tk.W, pady=2, padx=(20, 10))
        self.telegram_chat_id_var = tk.StringVar()
        telegram_chat_entry = ttk.Entry(
            frame,
            textvariable=self.telegram_chat_id_var,
            width=30,
            state=tk.DISABLED
        )
        telegram_chat_entry.grid(row=4, column=1, sticky=tk.W, pady=2)

        # KakaoTalk 알림 (미구현)
        kakao_frame = ttk.Frame(frame)
        kakao_frame.grid(row=5, column=0, columnspan=2, sticky=tk.W, pady=5)

        self.kakao_notification_var = tk.BooleanVar(value=False)
        kakao_check = ttk.Checkbutton(
            kakao_frame,
            text="KakaoTalk 알림 사용",
            variable=self.kakao_notification_var,
            state=tk.DISABLED
        )
        kakao_check.pack(side=tk.LEFT)

        ttk.Label(
            kakao_frame,
            text="(준비 중)",
            foreground="gray"
        ).pack(side=tk.LEFT, padx=5)

    def _create_task_settings(self, parent):
        """작업 설정"""
        frame = ttk.LabelFrame(parent, text="작업 설정", padding=10)
        frame.pack(fill=tk.X, pady=5)

        # 작업 간 대기 시간
        ttk.Label(frame, text="작업 간 대기 시간 (초):").grid(row=0, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.task_delay_var = tk.IntVar(value=30)
        ttk.Spinbox(
            frame,
            from_=5,
            to=300,
            textvariable=self.task_delay_var,
            width=10
        ).grid(row=0, column=1, sticky=tk.W, pady=5)

        # 동시 실행 최대 작업
        ttk.Label(frame, text="동시 실행 최대 작업:").grid(row=1, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.max_concurrent_var = tk.IntVar(value=16)
        ttk.Spinbox(
            frame,
            from_=1,
            to=16,
            textvariable=self.max_concurrent_var,
            width=10
        ).grid(row=1, column=1, sticky=tk.W, pady=5)

        # 작업 제한 시간
        ttk.Label(frame, text="작업 제한 시간 (초):").grid(row=2, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.task_timeout_var = tk.IntVar(value=120)
        ttk.Spinbox(
            frame,
            from_=30,
            to=600,
            textvariable=self.task_timeout_var,
            width=10
        ).grid(row=2, column=1, sticky=tk.W, pady=5)

        # 에러 발생 시 동작
        ttk.Label(frame, text="에러 발생 시:").grid(row=3, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.error_action_var = tk.StringVar(value="재시도")
        error_action_combo = ttk.Combobox(
            frame,
            textvariable=self.error_action_var,
            values=["재시도", "건너뛰기", "중지", "복구 시작"],
            state="readonly",
            width=15
        )
        error_action_combo.grid(row=3, column=1, sticky=tk.W, pady=5)

    def _create_network_settings(self, parent):
        """네트워크 설정"""
        frame = ttk.LabelFrame(parent, text="네트워크 설정", padding=10)
        frame.pack(fill=tk.X, pady=5)

        # IP 재사용 대기 시간
        ttk.Label(frame, text="IP 재사용 대기 시간 (분):").grid(row=0, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.ip_reuse_delay_var = tk.IntVar(value=10)
        ttk.Spinbox(
            frame,
            from_=1,
            to=60,
            textvariable=self.ip_reuse_delay_var,
            width=10
        ).grid(row=0, column=1, sticky=tk.W, pady=5)

        # 인터넷 우회 연결 제한 시간
        ttk.Label(frame, text="인터넷 우회 연결 제한 시간 (초):").grid(row=1, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.vpn_timeout_var = tk.IntVar(value=30)
        ttk.Spinbox(
            frame,
            from_=10,
            to=120,
            textvariable=self.vpn_timeout_var,
            width=10
        ).grid(row=1, column=1, sticky=tk.W, pady=5)

        # 네트워크 체크 주기
        ttk.Label(frame, text="네트워크 체크 주기 (초):").grid(row=2, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.network_check_interval_var = tk.IntVar(value=60)
        ttk.Spinbox(
            frame,
            from_=10,
            to=600,
            textvariable=self.network_check_interval_var,
            width=10
        ).grid(row=2, column=1, sticky=tk.W, pady=5)

    def _create_advanced_settings(self, parent):
        """고급 설정"""
        frame = ttk.LabelFrame(parent, text="고급 설정", padding=10)
        frame.pack(fill=tk.X, pady=5)

        # 디버그 모드
        self.debug_mode_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            frame,
            text="디버그 모드 (상세 로그 출력)",
            variable=self.debug_mode_var
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=2)

        # 스크린샷 저장
        self.save_screenshot_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            frame,
            text="오류 발생 시 스크린샷 자동 저장",
            variable=self.save_screenshot_var
        ).grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=2)

        # 안드로이드 연결 제한 시간
        ttk.Label(frame, text="안드로이드 연결 제한 시간 (초):").grid(row=2, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.adb_timeout_var = tk.IntVar(value=10)
        ttk.Spinbox(
            frame,
            from_=5,
            to=60,
            textvariable=self.adb_timeout_var,
            width=10
        ).grid(row=2, column=1, sticky=tk.W, pady=5)

        # 자동 클릭 재시도
        ttk.Label(frame, text="자동 클릭 재시도 횟수:").grid(row=3, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.ui_retry_var = tk.IntVar(value=2)
        ttk.Spinbox(
            frame,
            from_=1,
            to=10,
            textvariable=self.ui_retry_var,
            width=10
        ).grid(row=3, column=1, sticky=tk.W, pady=5)

    def _create_accessibility_settings(self, parent):
        """접근성 설정 (Accessibility Settings)"""
        frame = ttk.LabelFrame(parent, text="♿ 접근성 설정", padding=10)
        frame.pack(fill=tk.X, pady=5)
        
        # High-contrast theme toggle
        self.high_contrast_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            frame,
            text="고대비 테마 사용 (시각 장애인 지원)",
            variable=self.high_contrast_var,
            command=self._toggle_high_contrast
        ).grid(row=0, column=0, columnspan=3, sticky=tk.W, pady=2)
        
        # Font scaling
        ttk.Label(frame, text="글꼴 크기 배율:").grid(row=1, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.font_scale_var = tk.IntVar(value=100)
        font_scale_slider = ttk.Scale(
            frame,
            from_=100,
            to=200,
            orient=tk.HORIZONTAL,
            variable=self.font_scale_var,
            command=self._update_font_scale_label
        )
        font_scale_slider.grid(row=1, column=1, sticky=tk.EW, pady=5)
        
        self.font_scale_label = ttk.Label(frame, text="100%")
        self.font_scale_label.grid(row=1, column=2, sticky=tk.W, padx=(5, 0))
        
        # Keyboard shortcuts button
        from gui.components.colored_widgets import ColoredButton
        ColoredButton(
            frame,
            text="⌨️ 키보드 단축키 보기",
            command=self._show_keyboard_shortcuts,
            button_type="info",
            width=25,
            tooltip="View all keyboard shortcuts"
        ).grid(row=2, column=0, columnspan=3, pady=10)
        
        # Configure grid column weights for proper resizing
        frame.columnconfigure(1, weight=1)

    def _create_animation_settings(self, parent):
        """애니메이션 설정 (Animation Settings)"""
        frame = ttk.LabelFrame(parent, text="🎨 애니메이션 설정", padding=10)
        frame.pack(fill=tk.X, pady=5)
        
        # Animation enable/disable toggle
        self.animations_enabled_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            frame,
            text="애니메이션 효과 사용 (버튼, 프로그레스바, 알림 등)",
            variable=self.animations_enabled_var,
            command=self._toggle_animations
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=2)
        
        # Animation speed control
        ttk.Label(frame, text="애니메이션 속도:").grid(row=1, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.animation_speed_var = tk.IntVar(value=100)
        speed_slider = ttk.Scale(
            frame,
            from_=50,
            to=200,
            orient=tk.HORIZONTAL,
            variable=self.animation_speed_var,
            command=self._update_animation_speed
        )
        speed_slider.grid(row=1, column=1, sticky=tk.EW, pady=5)
        
        self.animation_speed_label = ttk.Label(frame, text="100% (보통)")
        self.animation_speed_label.grid(row=1, column=2, sticky=tk.W, padx=(5, 0))
        
        # Info label
        ttk.Label(
            frame,
            text="ℹ️ 성능 향상이 필요하거나 움직임에 민감한 경우 애니메이션을 비활성화하세요",
            wraplength=600,
            font=("맑은 고딕", 9),
            foreground="#666666"
        ).grid(row=2, column=0, columnspan=3, sticky=tk.W, pady=(10, 0))
        
        # Configure grid column weights
        frame.columnconfigure(1, weight=1)
    
    def _toggle_animations(self):
        """Toggle animations on/off"""
        from gui.components.animations import get_animation_manager
        animation_manager = get_animation_manager()
        
        enabled = self.animations_enabled_var.get()
        animation_manager.set_enabled(enabled)
        
        # Show toast notification (if animations enabled)
        if enabled and hasattr(self.controller.main_window, 'toast'):
            self.controller.main_window.toast.show_success("애니메이션이 활성화되었습니다")
        elif not enabled:
            # Use messagebox as fallback when animations disabled
            from tkinter import messagebox
            messagebox.showinfo("애니메이션", "애니메이션이 비활성화되었습니다")
    
    def _update_animation_speed(self, value):
        """Update animation speed label and apply speed multiplier"""
        speed = int(float(value))
        
        # Update label with Korean descriptions
        if speed < 75:
            desc = "매우 빠름"
        elif speed < 90:
            desc = "빠름"
        elif speed <= 110:
            desc = "보통"
        elif speed <= 150:
            desc = "느림"
        else:
            desc = "매우 느림"
        
        self.animation_speed_label.config(text=f"{speed}% ({desc})")
        
        # Apply speed multiplier to animation config
        from gui.components.animations import ANIMATION_CONFIG
        base_durations = {
            "button_press_duration": 100,
            "fade_duration": 200,
            "slide_duration": 250,
            "pulse_duration": 1000,
        }
        
        # Adjust durations based on speed (inverse relationship)
        multiplier = 100 / speed  # 50% speed = 2x duration, 200% speed = 0.5x duration
        for key, base_value in base_durations.items():
            ANIMATION_CONFIG[key] = int(base_value * multiplier)

    def _create_action_buttons(self):
        """하단 액션 버튼"""
        button_frame = ttk.Frame(self.frame)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        ColoredButton(
            button_frame,
            text=f"{ACTION_EMOJIS['save']} 저장",
            command=self.save_settings,
            button_type="success",
            width=15
        ).pack(side=tk.LEFT, padx=5)

        ColoredButton(
            button_frame,
            text=f"{ACTION_EMOJIS['refresh']} 기본값으로 복원",
            command=self.reset_to_defaults,
            button_type="warning",
            width=20
        ).pack(side=tk.LEFT, padx=5)

        ColoredButton(
            button_frame,
            text=f"{ACTION_EMOJIS['settings']} 적용",
            command=self.apply_settings,
            button_type="primary",
            width=15
        ).pack(side=tk.LEFT, padx=5)

    def _toggle_high_contrast(self):
        """Toggle high-contrast theme"""
        if self.high_contrast_var.get():
            # Apply high-contrast theme
            from gui.themes.high_contrast import apply_high_contrast_theme
            import gui.constants
            apply_high_contrast_theme(gui.constants)
            self.controller.log_info("고대비 테마 활성화 (High-contrast theme enabled)")
        else:
            # Restore default theme (reload constants)
            import importlib
            import gui.constants
            importlib.reload(gui.constants)
            self.controller.log_info("기본 테마 복원 (Default theme restored)")
        
        # Notify user to restart for full effect
        import tkinter.messagebox as messagebox
        messagebox.showinfo(
            "테마 변경 (Theme Change)",
            "테마 변경 사항은 재시작 후 완전히 적용됩니다.\n(Theme changes will take full effect after restart.)"
        )
    
    def _update_font_scale_label(self, value):
        """Update font scale percentage label"""
        scale = int(float(value))
        self.font_scale_label.config(text=f"{scale}%")
    
    def _show_keyboard_shortcuts(self):
        """Show keyboard shortcuts dialog"""
        # Get shortcut manager from main window
        if hasattr(self.controller, 'main_window') and hasattr(self.controller.main_window, 'shortcut_manager'):
            self.controller.main_window.shortcut_manager.show_shortcuts_dialog()
        else:
            import tkinter.messagebox as messagebox
            messagebox.showinfo(
                "키보드 단축키",
                "단축키 정보:\n\n" +
                "Ctrl+R - 디바이스 새로고침\n" +
                "Ctrl+S - 로그 저장\n" +
                "Ctrl+Q - 프로그램 종료\n" +
                "Ctrl+K - 단축키 보기\n" +
                "Ctrl+H - 도움말\n" +
                "Ctrl+Tab - 다음 탭\n" +
                "Ctrl+Shift+Tab - 이전 탭"
            )

    def _load_settings(self):
        """설정 로드"""
        settings = self.controller.load_settings()

        # 복구 시스템
        self.auto_recovery_var.set(settings.get("auto_recovery", True))
        self.immediate_recovery_var.set(settings.get("immediate_recovery", True))
        self.retry_count_var.set(settings.get("retry_count", 3))
        self.recovery_fail_action_var.set(settings.get("recovery_fail_action", "방법 4로 전환"))
        self.youtube_reset_wait_var.set(settings.get("youtube_reset_wait", 5))

        # 알림
        self.system_notification_var.set(settings.get("system_notification", True))
        self.sound_notification_var.set(settings.get("sound_notification", True))

        # 작업
        self.task_delay_var.set(settings.get("task_delay", 30))
        self.max_concurrent_var.set(settings.get("max_concurrent", 16))
        self.task_timeout_var.set(settings.get("task_timeout", 120))
        self.error_action_var.set(settings.get("error_action", "재시도"))

        # 네트워크
        self.ip_reuse_delay_var.set(settings.get("ip_reuse_delay", 10))
        self.vpn_timeout_var.set(settings.get("vpn_timeout", 30))
        self.network_check_interval_var.set(settings.get("network_check_interval", 60))

        # 고급
        self.debug_mode_var.set(settings.get("debug_mode", False))
        self.save_screenshot_var.set(settings.get("save_screenshot", True))
        self.adb_timeout_var.set(settings.get("adb_timeout", 10))
        self.ui_retry_var.set(settings.get("ui_retry", 2))
        
        # 접근성 (Accessibility)
        self.high_contrast_var.set(settings.get("high_contrast_theme", False))
        self.font_scale_var.set(settings.get("font_scale", 100))
        
        # Apply high-contrast theme if enabled
        if self.high_contrast_var.get():
            from gui.themes.high_contrast import apply_high_contrast_theme
            import gui.constants
            apply_high_contrast_theme(gui.constants)
        
        # 애니메이션 (Animation)
        self.animations_enabled_var.set(settings.get("animations_enabled", True))
        self.animation_speed_var.set(settings.get("animation_speed", 100))
        
        # Apply animation settings
        from gui.components.animations import get_animation_manager, ANIMATION_CONFIG
        animation_manager = get_animation_manager()
        animation_manager.set_enabled(self.animations_enabled_var.get())
        
        # Apply animation speed
        speed = self.animation_speed_var.get()
        multiplier = 100 / speed
        base_durations = {
            "button_press_duration": 100,
            "fade_duration": 200,
            "slide_duration": 250,
            "pulse_duration": 1000,
        }
        for key, base_value in base_durations.items():
            ANIMATION_CONFIG[key] = int(base_value * multiplier)

    def save_settings(self):
        """설정 저장"""
        settings = self._collect_settings()

        if self.controller.save_settings(settings):
            messagebox.showinfo("성공", "설정이 저장되었습니다.")
        else:
            messagebox.showerror("오류", "설정 저장에 실패했습니다.")

    def apply_settings(self):
        """설정 적용 (저장 없이)"""
        settings = self._collect_settings()
        self.controller.apply_settings(settings)
        messagebox.showinfo("적용 완료", "설정이 적용되었습니다.")

    def reset_to_defaults(self):
        """기본값으로 복원"""
        if messagebox.askyesno("확인", "모든 설정을 기본값으로 복원하시겠습니까?"):
            defaults = self.controller.get_default_settings()
            self.settings = defaults
            self._load_settings()
            messagebox.showinfo("완료", "기본값으로 복원되었습니다.")

    def _collect_settings(self) -> Dict:
        """현재 UI 값을 딕셔너리로 수집"""
        return {
            # 복구 시스템
            "auto_recovery": self.auto_recovery_var.get(),
            "immediate_recovery": self.immediate_recovery_var.get(),
            "retry_count": self.retry_count_var.get(),
            "recovery_fail_action": self.recovery_fail_action_var.get(),
            "youtube_reset_wait": self.youtube_reset_wait_var.get(),

            # 알림
            "system_notification": self.system_notification_var.get(),
            "sound_notification": self.sound_notification_var.get(),
            "telegram_notification": self.telegram_notification_var.get(),
            "telegram_token": self.telegram_token_var.get(),
            "telegram_chat_id": self.telegram_chat_id_var.get(),
            "kakao_notification": self.kakao_notification_var.get(),

            # 작업
            "task_delay": self.task_delay_var.get(),
            "max_concurrent": self.max_concurrent_var.get(),
            "task_timeout": self.task_timeout_var.get(),
            "error_action": self.error_action_var.get(),

            # 네트워크
            "ip_reuse_delay": self.ip_reuse_delay_var.get(),
            "vpn_timeout": self.vpn_timeout_var.get(),
            "network_check_interval": self.network_check_interval_var.get(),

            # 고급
            "debug_mode": self.debug_mode_var.get(),
            "save_screenshot": self.save_screenshot_var.get(),
            "adb_timeout": self.adb_timeout_var.get(),
            "ui_retry": self.ui_retry_var.get(),
            
            # 접근성 (Accessibility)
            "high_contrast_theme": self.high_contrast_var.get(),
            "font_scale": self.font_scale_var.get(),
            
            # 애니메이션 (Animation)
            "animations_enabled": self.animations_enabled_var.get(),
            "animation_speed": self.animation_speed_var.get()
        }