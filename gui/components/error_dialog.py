"""
Smart Error Dialog Component for PhoneBoard GUI

Transforms cryptic error messages into actionable solutions with:
- Clear problem description in plain Korean
- Multiple solution buttons (one-click fixes)
- Collapsible technical details
- Copy to clipboard functionality
- Context-aware help links

Usage:
    from gui.components.error_dialog import show_error, ErrorSolutionRegistry

    # Show enhanced error dialog
    show_error(parent, "adb_not_found", controller)

    # Or use builder pattern for custom errors
    ErrorDialogBuilder(parent) \
        .set_title("작업 실패") \
        .set_message("선택한 디바이스를 찾을 수 없습니다") \
        .add_solution("다시 스캔", lambda: rescan_devices()) \
        .add_solution("도움말 보기", lambda: open_help()) \
        .show()
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, List, Tuple, Optional
import traceback
import webbrowser


class SmartErrorDialog:
    """
    Enhanced error dialog with actionable solutions.

    Features:
    - User-friendly error title and message
    - Multiple solution buttons (auto-fixes)
    - Expandable technical details section
    - Copy error info to clipboard
    - Help documentation links
    """

    def __init__(
        self,
        parent,
        title: str,
        message: str,
        solutions: List[Tuple[str, Callable]] = None,
        technical_details: str = "",
        help_url: str = ""
    ):
        """
        Initialize smart error dialog.

        Args:
            parent: Parent Tkinter widget
            title: User-friendly error title (e.g., "안드로이드 연결을 찾을 수 없습니다")
            message: Clear explanation of the problem
            solutions: List of (button_text, callback) tuples for fix actions
            technical_details: Collapsible technical error info (stack trace, etc.)
            help_url: Optional URL to documentation/help page
        """
        self.parent = parent
        self.title = title
        self.message = message
        self.solutions = solutions or []
        self.technical_details = technical_details
        self.help_url = help_url
        self.dialog = None
        self.details_expanded = False

    def show(self):
        """Display the error dialog."""
        # Create modal dialog
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title(self.title)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Center on parent
        self.dialog.geometry("500x400")
        self._center_on_parent()

        # Main frame
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Error icon and title
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(
            header_frame,
            text="⚠️",
            font=("맑은 고딕", 24)
        ).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Label(
            header_frame,
            text=self.title,
            font=("맑은 고딕", 14, "bold"),
            foreground="#d32f2f"
        ).pack(side=tk.LEFT)

        # Error message
        message_frame = ttk.LabelFrame(main_frame, text="문제 설명", padding=10)
        message_frame.pack(fill=tk.X, pady=10)

        message_label = ttk.Label(
            message_frame,
            text=self.message,
            wraplength=440,
            justify=tk.LEFT
        )
        message_label.pack()

        # Solutions section
        if self.solutions:
            solutions_frame = ttk.LabelFrame(main_frame, text="해결 방법", padding=10)
            solutions_frame.pack(fill=tk.X, pady=10)

            ttk.Label(
                solutions_frame,
                text="아래 버튼을 클릭하여 문제를 해결하세요:",
                font=("맑은 고딕", 9)
            ).pack(anchor=tk.W, pady=(0, 5))

            for button_text, callback in self.solutions:
                btn = ttk.Button(
                    solutions_frame,
                    text=button_text,
                    command=lambda cb=callback: self._execute_solution(cb),
                    width=40
                )
                btn.pack(pady=2)

        # Technical details (collapsible)
        if self.technical_details:
            self.details_frame = ttk.Frame(main_frame)
            self.details_frame.pack(fill=tk.BOTH, expand=True, pady=10)

            self.details_toggle_btn = ttk.Button(
                self.details_frame,
                text="▶ 기술 세부사항 보기",
                command=self._toggle_details
            )
            self.details_toggle_btn.pack(anchor=tk.W)

            self.details_text_frame = ttk.Frame(self.details_frame)
            # Hidden by default

            scrollbar = ttk.Scrollbar(self.details_text_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            self.details_text = tk.Text(
                self.details_text_frame,
                height=8,
                wrap=tk.WORD,
                font=("Consolas", 8),
                yscrollcommand=scrollbar.set
            )
            self.details_text.pack(fill=tk.BOTH, expand=True)
            scrollbar.config(command=self.details_text.yview)

            self.details_text.insert("1.0", self.technical_details)
            self.details_text.config(state=tk.DISABLED)

        # Bottom buttons
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.pack(fill=tk.X, pady=(10, 0))

        if self.technical_details:
            ttk.Button(
                bottom_frame,
                text="📋 오류 정보 복사",
                command=self._copy_to_clipboard
            ).pack(side=tk.LEFT, padx=2)

        if self.help_url:
            ttk.Button(
                bottom_frame,
                text="📖 도움말 보기",
                command=lambda: webbrowser.open(self.help_url)
            ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            bottom_frame,
            text="닫기",
            command=self.dialog.destroy
        ).pack(side=tk.RIGHT, padx=2)

        # Bind Escape key
        self.dialog.bind("<Escape>", lambda e: self.dialog.destroy())

    def _center_on_parent(self):
        """Center dialog on parent window."""
        self.dialog.update_idletasks()
        parent_x = self.parent.winfo_rootx()
        parent_y = self.parent.winfo_rooty()
        parent_width = self.parent.winfo_width()
        parent_height = self.parent.winfo_height()

        dialog_width = self.dialog.winfo_width()
        dialog_height = self.dialog.winfo_height()

        x = parent_x + (parent_width - dialog_width) // 2
        y = parent_y + (parent_height - dialog_height) // 2

        self.dialog.geometry(f"+{x}+{y}")

    def _toggle_details(self):
        """Toggle technical details visibility."""
        if self.details_expanded:
            self.details_text_frame.pack_forget()
            self.details_toggle_btn.config(text="▶ 기술 세부사항 보기")
            self.details_expanded = False
        else:
            self.details_text_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 0))
            self.details_toggle_btn.config(text="▼ 기술 세부사항 숨기기")
            self.details_expanded = True

    def _copy_to_clipboard(self):
        """Copy error details to clipboard."""
        clipboard_text = f"""[PhoneBoard 오류 정보]

제목: {self.title}

문제:
{self.message}

기술 세부사항:
{self.technical_details}
"""
        self.dialog.clipboard_clear()
        self.dialog.clipboard_append(clipboard_text)
        messagebox.showinfo("복사 완료", "오류 정보가 클립보드에 복사되었습니다.", parent=self.dialog)

    def _execute_solution(self, callback: Callable):
        """Execute solution callback and close dialog on success."""
        try:
            callback()
            self.dialog.destroy()
        except Exception as e:
            messagebox.showerror(
                "해결 실패",
                f"해결 방법 실행 중 오류가 발생했습니다:\n{str(e)}",
                parent=self.dialog
            )


class ErrorDialogBuilder:
    """
    Builder pattern for creating custom error dialogs.

    Example:
        ErrorDialogBuilder(parent) \
            .set_title("작업 실패") \
            .set_message("디바이스 연결이 끊어졌습니다") \
            .add_solution("재연결", reconnect_device) \
            .add_solution("새로고침", refresh_list) \
            .set_details(traceback.format_exc()) \
            .show()
    """

    def __init__(self, parent):
        self.parent = parent
        self.title = "오류"
        self.message = ""
        self.solutions = []
        self.technical_details = ""
        self.help_url = ""

    def set_title(self, title: str):
        """Set error dialog title."""
        self.title = title
        return self

    def set_message(self, message: str):
        """Set user-friendly error message."""
        self.message = message
        return self

    def add_solution(self, button_text: str, callback: Callable):
        """Add a solution button."""
        self.solutions.append((button_text, callback))
        return self

    def set_details(self, technical_details: str):
        """Set collapsible technical details."""
        self.technical_details = technical_details
        return self

    def set_help_url(self, url: str):
        """Set help documentation URL."""
        self.help_url = url
        return self

    def show(self):
        """Build and show the error dialog."""
        dialog = SmartErrorDialog(
            self.parent,
            self.title,
            self.message,
            self.solutions,
            self.technical_details,
            self.help_url
        )
        dialog.show()
        return dialog


class ErrorSolutionRegistry:
    """
    Registry of predefined error solutions.

    Provides quick access to common error dialogs with pre-configured solutions.
    """

    @staticmethod
    def adb_not_found(parent, controller):
        """안드로이드 연결 프로그램이 설치되지 않음"""
        return (
            ErrorDialogBuilder(parent)
            .set_title("안드로이드 연결을 찾을 수 없습니다")
            .set_message(
                "컴퓨터에 안드로이드 연결 프로그램이 설치되어 있지 않거나\n"
                "PATH 환경변수에 등록되지 않았습니다.\n\n"
                "PhoneBoard는 안드로이드 연결 프로그램을 사용하여 핸드폰과 통신합니다."
            )
            .add_solution("📥 자동 설치 (권장)", lambda: controller.auto_install_adb())
            .add_solution("📖 수동 설치 가이드 보기", lambda: webbrowser.open("https://developer.android.com/tools/adb"))
            .add_solution("🔍 시스템 재스캔", lambda: controller.rescan_adb())
            .set_help_url("docs/guides/ADB_INSTALLATION_GUIDE.md")
            .show()
        )

    @staticmethod
    def no_devices_found(parent, controller):
        """연결된 디바이스 없음"""
        return (
            ErrorDialogBuilder(parent)
            .set_title("디바이스를 찾을 수 없습니다")
            .set_message(
                "연결된 Android 디바이스가 없습니다.\n\n"
                "가능한 원인:\n"
                "• USB 케이블이 연결되지 않음\n"
                "• USB 디버깅이 활성화되지 않음\n"
                "• 디바이스가 MTP/충전 모드로 설정됨\n"
                "• 안드로이드 연결 드라이버가 설치되지 않음"
            )
            .add_solution("🔄 디바이스 재스캔", lambda: controller.scan_devices())
            .add_solution("📖 연결 가이드 보기", lambda: webbrowser.open("docs/guides/DEVICE_CONNECTION_GUIDE.md"))
            .set_help_url("docs/guides/TROUBLESHOOTING.md#no-devices")
            .show()
        )

    @staticmethod
    def device_offline(parent, controller, device_id: str):
        """디바이스 오프라인 상태"""
        return (
            ErrorDialogBuilder(parent)
            .set_title("디바이스가 오프라인 상태입니다")
            .set_message(
                f"디바이스 {device_id}에 연결할 수 없습니다.\n\n"
                "가능한 원인:\n"
                "• USB 연결이 불안정함\n"
                "• 디바이스가 절전 모드로 전환됨\n"
                "• 안드로이드 연결 서버가 응답하지 않음"
            )
            .add_solution("🔌 USB 재연결", lambda: controller.reconnect_device(device_id))
            .add_solution("🔄 안드로이드 연결 서버 재시작", lambda: controller.restart_adb_server())
            .add_solution("📱 디바이스 재시작", lambda: controller.reboot_device(device_id))
            .show()
        )

    # NOTE: YouTube APK 자동 설치 기능 주석 처리 (현재 미사용)
    # @staticmethod
    # def youtube_install_failed(parent, controller, device_id: str, error_msg: str):
    #     """YouTube APK 설치 실패"""
    #     return (
    #         ErrorDialogBuilder(parent)
    #         .set_title("YouTube 설치 실패")
    #         .set_message(
    #             f"디바이스 {device_id}에 YouTube를 설치하지 못했습니다.\n\n"
    #             "일반적인 원인:\n"
    #             "• 저장 공간 부족\n"
    #             "• 기존 YouTube 버전 충돌\n"
    #             "• APK 파일 손상"
    #         )
    #         .add_solution("🗑️ 기존 YouTube 제거 후 재설치", lambda: controller.force_reinstall_youtube(device_id))
    #         .add_solution("📥 최신 APK 다운로드", lambda: controller.download_latest_youtube_apk())
    #         .add_solution("🔍 저장 공간 확인", lambda: controller.check_device_storage(device_id))
    #         .set_details(f"오류 메시지:\n{error_msg}")
    #         .show()
    #     )

    @staticmethod
    def nekobox_deploy_failed(parent, controller, device_id: str, level: int, error_msg: str):
        """인터넷 우회 설정 실패"""
        level_names = {
            1: "설정 파일",
            2: "자동 클릭",
            3: "고정 좌표",
            4: "반자동"
        }
        level_name = level_names.get(level, f"방법 {level}")

        return (
            ErrorDialogBuilder(parent)
            .set_title(f"인터넷 우회 설정 실패 (방법 {level})")
            .set_message(
                f"디바이스 {device_id}에 인터넷 우회 설정을 실패했습니다.\n\n"
                f"사용한 방식: {level_name}\n\n"
                "권장 해결 방법:\n"
                f"• 방법 {level + 1}로 다시 시도 (더 안정적)\n"
                "• 디바이스 화면 확인 (수동 개입 필요 가능성)"
            )
            .add_solution(f"↗️ 방법 {level + 1}로 재시도", lambda: controller.retry_nekobox_deploy(device_id, level + 1))
            .add_solution("🎯 방법 4 (100% 성공) 사용", lambda: controller.retry_nekobox_deploy(device_id, 4))
            .add_solution("📱 디바이스 화면 확인 (Laixi)", lambda: controller.open_laixi())
            .set_details(f"오류 메시지:\n{error_msg}")
            .show()
        )

    @staticmethod
    def network_error(parent, controller, error_msg: str):
        """네트워크 오류"""
        return (
            ErrorDialogBuilder(parent)
            .set_title("네트워크 연결 오류")
            .set_message(
                "인터넷 연결에 문제가 있습니다.\n\n"
                "가능한 원인:\n"
                "• WiFi/이더넷 연결 끊김\n"
                "• 중계 서버 응답 없음\n"
                "• 방화벽/보안 프로그램 차단"
            )
            .add_solution("🔄 네트워크 재연결", lambda: controller.reconnect_network())
            .add_solution("🔍 연결 상태 확인", lambda: controller.check_network_status())
            .set_details(f"오류 메시지:\n{error_msg}")
            .show()
        )

    @staticmethod
    def permission_denied(parent, controller, operation: str):
        """권한 거부"""
        return (
            ErrorDialogBuilder(parent)
            .set_title("권한이 부족합니다")
            .set_message(
                f"작업을 수행할 권한이 없습니다: {operation}\n\n"
                "가능한 원인:\n"
                "• 관리자 권한 필요\n"
                "• 파일/폴더 접근 권한 없음\n"
                "• 디바이스가 잠금 상태"
            )
            .add_solution("👑 관리자 권한으로 재시작", lambda: controller.restart_as_admin())
            .add_solution("🔓 디바이스 잠금 해제 확인", lambda: messagebox.showinfo("안내", "디바이스 화면을 잠금 해제한 후 다시 시도하세요.", parent=parent))
            .show()
        )

    @staticmethod
    def insufficient_storage(parent, controller, device_id: str, required_mb: int, available_mb: int):
        """저장 공간 부족"""
        return (
            ErrorDialogBuilder(parent)
            .set_title("저장 공간 부족")
            .set_message(
                f"디바이스 {device_id}의 저장 공간이 부족합니다.\n\n"
                f"필요: {required_mb}MB\n"
                f"사용 가능: {available_mb}MB\n"
                f"부족: {required_mb - available_mb}MB"
            )
            .add_solution("🗑️ 캐시 정리", lambda: controller.clear_device_cache(device_id))
            .add_solution("📦 불필요한 앱 제거", lambda: messagebox.showinfo("안내", "디바이스에서 수동으로 불필요한 앱을 제거해주세요.", parent=parent))
            .show()
        )

    @staticmethod
    def json_parse_error(parent, controller, file_path: str, error_msg: str):
        """JSON 파일 파싱 오류"""
        return (
            ErrorDialogBuilder(parent)
            .set_title("설정 파일 오류")
            .set_message(
                f"설정 파일을 읽을 수 없습니다:\n{file_path}\n\n"
                "파일 형식이 올바르지 않습니다.\n"
                "JSON 문법 오류가 있을 수 있습니다."
            )
            .add_solution("📝 파일 열기 (수동 수정)", lambda: controller.open_file_in_editor(file_path))
            .add_solution("🔄 기본값으로 복원", lambda: controller.restore_default_config(file_path))
            .set_details(f"파싱 오류:\n{error_msg}")
            .show()
        )


# Convenience function for quick error display
def show_error(parent, error_type: str, controller, **kwargs):
    """
    Show predefined error dialog by type.

    Args:
        parent: Parent widget
        error_type: Error type key (e.g., "adb_not_found", "no_devices_found")
        controller: GUIController instance for solution callbacks
        **kwargs: Additional arguments for specific error types

    Example:
        show_error(parent, "adb_not_found", controller)
        show_error(parent, "device_offline", controller, device_id="98891a424446354950")
    """
    registry = ErrorSolutionRegistry()

    error_handlers = {
        "adb_not_found": lambda: registry.adb_not_found(parent, controller),
        "no_devices_found": lambda: registry.no_devices_found(parent, controller),
        "device_offline": lambda: registry.device_offline(parent, controller, kwargs.get("device_id", "Unknown")),
        "youtube_install_failed": lambda: registry.youtube_install_failed(
            parent, controller,
            kwargs.get("device_id", "Unknown"),
            kwargs.get("error_msg", "")
        ),
        "nekobox_deploy_failed": lambda: registry.nekobox_deploy_failed(
            parent, controller,
            kwargs.get("device_id", "Unknown"),
            kwargs.get("level", 2),
            kwargs.get("error_msg", "")
        ),
        "network_error": lambda: registry.network_error(parent, controller, kwargs.get("error_msg", "")),
        "permission_denied": lambda: registry.permission_denied(parent, controller, kwargs.get("operation", "Unknown")),
        "insufficient_storage": lambda: registry.insufficient_storage(
            parent, controller,
            kwargs.get("device_id", "Unknown"),
            kwargs.get("required_mb", 0),
            kwargs.get("available_mb", 0)
        ),
        "json_parse_error": lambda: registry.json_parse_error(
            parent, controller,
            kwargs.get("file_path", ""),
            kwargs.get("error_msg", "")
        ),
    }

    handler = error_handlers.get(error_type)
    if handler:
        handler()
    else:
        # Fallback to simple error dialog
        messagebox.showerror("오류", f"알 수 없는 오류 타입: {error_type}", parent=parent)
