"""
Custom Dialogs
커스텀 다이얼로그 및 알림
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, List, Callable


class ProgressDialog:
    """진행률 다이얼로그"""

    def __init__(self, parent, title: str, message: str):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("400x150")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        # 메시지
        self.message_label = ttk.Label(
            self.dialog,
            text=message,
            font=("Arial", 10)
        )
        self.message_label.pack(pady=20)

        # 진행률 바
        self.progress_bar = ttk.Progressbar(
            self.dialog,
            length=350,
            mode='determinate'
        )
        self.progress_bar.pack(pady=10)

        # 취소 버튼
        self.cancel_button = ttk.Button(
            self.dialog,
            text="취소",
            command=self.cancel
        )
        self.cancel_button.pack(pady=10)

        self.cancelled = False

    def update(self, progress: int, message: Optional[str] = None):
        """진행률 업데이트"""
        self.progress_bar['value'] = progress
        if message:
            self.message_label.config(text=message)
        self.dialog.update()

    def cancel(self):
        """취소"""
        self.cancelled = True
        self.dialog.destroy()

    def is_cancelled(self) -> bool:
        """취소 여부"""
        return self.cancelled

    def close(self):
        """닫기"""
        self.dialog.destroy()


class DeviceSelectDialog:
    """디바이스 선택 다이얼로그"""

    def __init__(self, parent, devices: List[str], title: str = "디바이스 선택"):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("400x300")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.selected_devices = []

        # 리스트박스 + 스크롤바
        frame = ttk.Frame(self.dialog)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        scrollbar = ttk.Scrollbar(frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(
            frame,
            selectmode=tk.MULTIPLE,
            yscrollcommand=scrollbar.set
        )
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.listbox.yview)

        # 디바이스 추가
        for device in devices:
            self.listbox.insert(tk.END, device)

        # 버튼
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(
            button_frame,
            text="전체 선택",
            command=self.select_all
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame,
            text="확인",
            command=self.confirm
        ).pack(side=tk.RIGHT, padx=5)

        ttk.Button(
            button_frame,
            text="취소",
            command=self.cancel
        ).pack(side=tk.RIGHT, padx=5)

    def select_all(self):
        """전체 선택"""
        self.listbox.selection_set(0, tk.END)

    def confirm(self):
        """확인"""
        indices = self.listbox.curselection()
        self.selected_devices = [self.listbox.get(i) for i in indices]
        self.dialog.destroy()

    def cancel(self):
        """취소"""
        self.selected_devices = []
        self.dialog.destroy()

    def get_selected(self) -> List[str]:
        """선택된 디바이스 반환"""
        return self.selected_devices


class LogViewerDialog:
    """로그 뷰어 다이얼로그"""

    def __init__(self, parent, logs: str, title: str = "로그 보기"):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("800x600")
        self.dialog.transient(parent)

        # Text 위젯 + 스크롤바
        frame = ttk.Frame(self.dialog)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        scrollbar = ttk.Scrollbar(frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.text = tk.Text(
            frame,
            wrap=tk.WORD,
            yscrollcommand=scrollbar.set,
            font=("Consolas", 9)
        )
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.text.yview)

        # 로그 삽입
        self.text.insert("1.0", logs)
        self.text.config(state=tk.DISABLED)

        # 닫기 버튼
        ttk.Button(
            self.dialog,
            text="닫기",
            command=self.dialog.destroy
        ).pack(pady=10)


class ConfirmDialog:
    """확인 다이얼로그 (커스텀 버튼)"""

    def __init__(
        self,
        parent,
        title: str,
        message: str,
        buttons: List[str] = ["확인", "취소"]
    ):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("350x150")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.result = None

        # 메시지
        ttk.Label(
            self.dialog,
            text=message,
            wraplength=300,
            justify=tk.CENTER
        ).pack(pady=20)

        # 버튼
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(pady=10)

        for i, button_text in enumerate(buttons):
            ttk.Button(
                button_frame,
                text=button_text,
                command=lambda idx=i: self.set_result(idx)
            ).pack(side=tk.LEFT, padx=5)

    def set_result(self, idx: int):
        """결과 설정"""
        self.result = idx
        self.dialog.destroy()

    def get_result(self) -> Optional[int]:
        """결과 반환"""
        self.dialog.wait_window()
        return self.result


class InputDialog:
    """입력 다이얼로그"""

    def __init__(
        self,
        parent,
        title: str,
        prompt: str,
        default: str = ""
    ):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("400x150")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.result = None

        # 프롬프트
        ttk.Label(
            self.dialog,
            text=prompt
        ).pack(pady=10)

        # 입력 필드
        self.entry = ttk.Entry(self.dialog, width=40)
        self.entry.pack(pady=10)
        self.entry.insert(0, default)
        self.entry.focus()
        self.entry.bind("<Return>", lambda e: self.confirm())

        # 버튼
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(pady=10)

        ttk.Button(
            button_frame,
            text="확인",
            command=self.confirm
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame,
            text="취소",
            command=self.cancel
        ).pack(side=tk.LEFT, padx=5)

    def confirm(self):
        """확인"""
        self.result = self.entry.get()
        self.dialog.destroy()

    def cancel(self):
        """취소"""
        self.result = None
        self.dialog.destroy()

    def get_result(self) -> Optional[str]:
        """결과 반환"""
        self.dialog.wait_window()
        return self.result


def show_info(parent, title: str, message: str):
    """정보 메시지박스"""
    messagebox.showinfo(title, message, parent=parent)


def show_warning(parent, title: str, message: str):
    """경고 메시지박스"""
    messagebox.showwarning(title, message, parent=parent)


def show_error(parent, title: str, message: str):
    """오류 메시지박스"""
    messagebox.showerror(title, message, parent=parent)


def ask_yes_no(parent, title: str, message: str) -> bool:
    """예/아니오 확인"""
    return messagebox.askyesno(title, message, parent=parent)


def ask_ok_cancel(parent, title: str, message: str) -> bool:
    """확인/취소 확인"""
    return messagebox.askokcancel(title, message, parent=parent)


class ToastNotification:
    """
    토스트 알림 (화면 우하단에 나타났다 사라지는 알림)
    """

    def __init__(self, parent, message: str, duration: int = 3000, notification_type: str = "info"):
        """
        Args:
            parent: 부모 윈도우
            message: 표시할 메시지
            duration: 표시 시간 (밀리초)
            notification_type: 알림 타입 ("info", "success", "warning", "error")
        """
        # 🛡️ Defensive: duration이 정수가 아니면 기본값 사용
        if not isinstance(duration, int):
            import logging
            logging.warning(f"Invalid duration type: {type(duration).__name__} = {duration!r}. Using default 3000ms.")
            duration = 3000

        # 🛡️ Defensive: notification_type이 문자열이 아니면 기본값 사용
        if not isinstance(notification_type, str):
            import logging
            logging.warning(f"Invalid notification_type: {type(notification_type).__name__} = {notification_type!r}. Using 'info'.")
            notification_type = "info"

        self.parent = parent
        self.duration = duration

        # 토스트 윈도우 생성
        self.toast = tk.Toplevel(parent)
        self.toast.withdraw()  # 초기에는 숨김
        self.toast.overrideredirect(True)  # 테두리 없음
        self.toast.attributes("-topmost", True)  # 항상 위에

        # 타입별 색상
        colors = {
            "info": {"bg": "#2196F3", "fg": "white"},
            "success": {"bg": "#4CAF50", "fg": "white"},
            "warning": {"bg": "#FF9800", "fg": "white"},
            "error": {"bg": "#F44336", "fg": "white"}
        }
        color = colors.get(notification_type, colors["info"])

        # 프레임
        frame = tk.Frame(
            self.toast,
            bg=color["bg"],
            bd=2,
            relief=tk.RAISED
        )
        frame.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

        # 메시지 레이블
        label = tk.Label(
            frame,
            text=message,
            bg=color["bg"],
            fg=color["fg"],
            font=("Arial", 10, "bold"),
            padx=20,
            pady=10
        )
        label.pack()

        # 위치 계산 (화면 우하단)
        self.toast.update_idletasks()
        toast_width = self.toast.winfo_width()
        toast_height = self.toast.winfo_height()

        # 부모 윈도우 위치
        parent.update_idletasks()
        parent_x = parent.winfo_x()
        parent_y = parent.winfo_y()
        parent_width = parent.winfo_width()
        parent_height = parent.winfo_height()

        # 토스트 위치 (부모 윈도우 우하단에서 20px 떨어진 곳)
        x = parent_x + parent_width - toast_width - 20
        y = parent_y + parent_height - toast_height - 70  # 상태바 위

        self.toast.geometry(f"+{x}+{y}")

        # 표시
        self.toast.deiconify()
        self.toast.attributes("-alpha", 0.0)  # 투명도 0으로 시작

        # 페이드 인
        self._fade_in()

        # 자동 닫기 예약
        self.toast.after(duration, self._fade_out)

    def _fade_in(self, alpha: float = 0.0):
        """페이드 인 효과"""
        # 🛡️ Defensive: 토스트가 파괴되었는지 확인
        try:
            if alpha < 0.95 and self.toast.winfo_exists():
                alpha += 0.05
                self.toast.attributes("-alpha", alpha)
                self.toast.after(20, lambda: self._fade_in(alpha))
        except tk.TclError:
            # 토스트가 이미 파괴됨 - 무시
            pass

    def _fade_out(self, alpha: float = 0.95):
        """페이드 아웃 효과"""
        # 🛡️ Defensive: 토스트가 파괴되었는지 확인
        try:
            if not self.toast.winfo_exists():
                return

            if alpha > 0.0:
                alpha -= 0.05
                self.toast.attributes("-alpha", alpha)
                self.toast.after(20, lambda: self._fade_out(alpha))
            else:
                self.toast.destroy()
        except tk.TclError:
            # 토스트가 이미 파괴됨 - 무시
            pass


def show_toast(parent, message: str, duration: int = 3000, notification_type: str = "info"):
    """
    토스트 알림 표시 헬퍼 함수

    Args:
        parent: 부모 윈도우
        message: 표시할 메시지
        duration: 표시 시간 (밀리초, 기본 3초)
        notification_type: "info", "success", "warning", "error"
    """
    ToastNotification(parent, message, duration, notification_type)